document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("newsletter-form");
    if (!form) return;

    const button = form.querySelector("button");
    const email = document.getElementById("newsletter-email");
    const consent = document.getElementById("newsletter-consent");
    const consentText = document.getElementById("newsletter-consent-text");
    const status = document.getElementById("newsletter-status");
    let submitting = false;

    function executeRecaptcha() {
        const recaptcha = window.grecaptcha?.enterprise;
        const siteKey = form.dataset.recaptchaSiteKey;
        if (!recaptcha || !siteKey) {
            return Promise.reject(new Error("Security verification is unavailable."));
        }

        let timeout;
        return Promise.race([
            new Promise((resolve, reject) => {
                recaptcha.ready(async () => {
                    try {
                        const token = await recaptcha.execute(siteKey, { action: "subscription_submit" });
                        if (typeof token !== "string" || !token.trim()) {
                            throw new Error("Security verification returned an invalid token.");
                        }
                        resolve(token);
                    } catch (error) {
                        reject(error);
                    }
                });
            }),
            new Promise((_, reject) => {
                timeout = setTimeout(() => reject(new Error("Security verification timed out.")), 10000);
            }),
        ]).finally(() => clearTimeout(timeout));
    }

    function updateConsentVisibility() {
        consentText.hidden = !consent.checked;
    }

    consent.addEventListener("change", updateConsentVisibility);
    updateConsentVisibility();
    button.disabled = false;
    status.textContent = "";

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (submitting || !form.reportValidity()) return;

        submitting = true;
        button.disabled = true;
        status.textContent = "Subscribing...";

        try {
            let recaptchaToken;
            try {
                recaptchaToken = await executeRecaptcha();
            } catch {
                status.textContent = "Security verification could not be completed. Please try again.";
                return;
            }

            const response = await fetch(form.action, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": form.elements.csrfmiddlewaretoken.value,
                },
                body: JSON.stringify({
                    email: email.value.trim(),
                    source: form.elements.source.value,
                    consent: consent.checked,
                    consent_text_id: Number(form.elements.consent_text_id.value),
                    consent_text: consentText.textContent,
                    recaptchaToken,
                }),
            });
            const result = await response.json();
            if (!response.ok || result.success !== true) {
                status.textContent = result.error || "Please check your email and consent and try again.";
                return;
            }

            form.reset();
            updateConsentVisibility();
            status.textContent = "Subscription successful.";
        } catch (error) {
            console.error("Newsletter subscription failed:", error);
            status.textContent = "Subscription could not be completed. Please try again.";
        } finally {
            submitting = false;
            button.disabled = false;
        }
    });
});
