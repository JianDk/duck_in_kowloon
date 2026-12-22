import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const script = readFileSync(new URL("../static/js/newsletter.js", import.meta.url), "utf8");

function setup({ valid = true, checked = true, fetchImpl, recaptcha = true } = {}) {
    const button = { disabled: true };
    const email = { value: "  visitor@example.com  " };
    let consentChange;
    const consent = {
        checked,
        addEventListener: (event, handler) => {
            if (event === "change") consentChange = handler;
        },
    };
    const consentText = { textContent: "Consent wording", hidden: true };
    const status = { textContent: "" };
    let submit;
    let resets = 0;
    const form = {
        action: "/api/subscriptions/",
        dataset: { recaptchaSiteKey: "test-site-key" },
        elements: {
            csrfmiddlewaretoken: { value: "csrf-token" },
            consent_text_id: { value: "7" },
            source: { value: "coming_soon" },
        },
        querySelector: () => button,
        reportValidity: () => valid,
        addEventListener: (event, handler) => {
            if (event === "submit") submit = handler;
        },
        reset: () => { resets += 1; consent.checked = false; },
    };
    const elements = {
        "newsletter-form": form,
        "newsletter-email": email,
        "newsletter-consent": consent,
        "newsletter-consent-text": consentText,
        "newsletter-status": status,
    };
    const requests = [];
    const document = {
        getElementById: (id) => elements[id],
        addEventListener: (event, handler) => {
            if (event === "DOMContentLoaded") handler();
        },
    };
    const fetch = (...args) => {
        requests.push(args);
        return fetchImpl(...args);
    };
    const window = recaptcha ? {
        grecaptcha: {
            enterprise: {
                ready: (callback) => callback(),
                execute: async (siteKey, options) => {
                    assert.equal(siteKey, "test-site-key");
                    assert.deepEqual(options, { action: "subscription_submit" });
                    return "recaptcha-token";
                },
            },
        },
    } : {};
    vm.runInNewContext(script, {
        document,
        fetch,
        window,
        setTimeout,
        clearTimeout,
        console: { error() {} },
    });

    return {
        button,
        consentText,
        status,
        requests,
        get resets() { return resets; },
        setConsent: (value) => { consent.checked = value; consentChange(); },
        submit: () => submit({ preventDefault() {} }),
    };
}

test("consent wording follows checkbox state and hides after signup", async () => {
    const template = readFileSync(new URL("../templates/coming_soon.html", import.meta.url), "utf8");
    assert.match(template, /id="newsletter-consent-text" hidden/);
    const page = setup({
        checked: false,
        fetchImpl: async () => ({ ok: true, json: async () => ({ success: true }) }),
    });
    assert.equal(page.consentText.hidden, true);
    page.setConsent(true);
    assert.equal(page.consentText.hidden, false);
    page.setConsent(false);
    assert.equal(page.consentText.hidden, true);
    page.setConsent(true);
    await page.submit();
    assert.equal(page.consentText.hidden, true);
});

test("invalid inputs do not send a request", async () => {
    const page = setup({ valid: false });
    await page.submit();
    assert.equal(page.requests.length, 0);
    assert.equal(page.button.disabled, false);
});

test("valid signup sends consent and CSRF token and reports success", async () => {
    const page = setup({
        fetchImpl: async () => ({ ok: true, json: async () => ({ success: true }) }),
    });
    await page.submit();
    assert.equal(page.requests.length, 1);
    const [url, options] = page.requests[0];
    assert.equal(url, "/api/subscriptions/");
    assert.equal(options.headers["X-CSRFToken"], "csrf-token");
    assert.deepEqual(JSON.parse(options.body), {
        email: "visitor@example.com",
        source: "coming_soon",
        consent: true,
        consent_text_id: 7,
        consent_text: "Consent wording",
        recaptchaToken: "recaptcha-token",
    });
    assert.equal(page.resets, 1);
    assert.equal(page.status.textContent, "Subscription successful.");
    assert.equal(page.button.disabled, false);
});

test("signup does not reach the API if reCAPTCHA is unavailable", async () => {
    const page = setup({ recaptcha: false });
    await page.submit();
    assert.equal(page.requests.length, 0);
    assert.equal(page.status.textContent, "Security verification could not be completed. Please try again.");
    assert.equal(page.resets, 0);
    assert.equal(page.button.disabled, false);
});

test("server and network errors are shown without claiming success", async () => {
    for (const fetchImpl of [
        async () => ({ ok: false, json: async () => ({ error: "Please reload the page." }) }),
        async () => { throw new Error("offline"); },
    ]) {
        const page = setup({ fetchImpl });
        await page.submit();
        assert.notEqual(page.status.textContent, "Subscription successful.");
        assert.ok(page.status.textContent);
        assert.equal(page.resets, 0);
        assert.equal(page.button.disabled, false);
    }
});

test("a second submission is ignored while the first is pending", async () => {
    let resolve;
    const page = setup({ fetchImpl: () => new Promise((done) => { resolve = done; }) });
    const first = page.submit();
    await page.submit();
    assert.equal(page.requests.length, 1);
    assert.equal(page.button.disabled, true);
    resolve({ ok: true, json: async () => ({ success: true }) });
    await first;
    assert.equal(page.button.disabled, false);
});
