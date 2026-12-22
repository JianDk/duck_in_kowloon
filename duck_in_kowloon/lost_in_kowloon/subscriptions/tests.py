from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .models import ConsentText, Subscribers


class SubscribersAdminTests(TestCase):
    def test_staff_can_view_and_search_subscribers(self):
        user = get_user_model().objects.create_superuser(
            username="admin", password="test-password"
        )
        self.client.force_login(user)
        Subscribers.objects.create(email="first@example.com")
        Subscribers.objects.create(email="second@example.com")
        url = reverse("admin:subscriptions_subscribers_changelist")

        response = self.client.get(url)
        self.assertContains(response, "first@example.com")
        self.assertContains(response, "second@example.com")
        self.assertContains(response, "Subscribed at")

        response = self.client.get(url, {"q": "first@example.com"})
        self.assertContains(response, "first@example.com")
        self.assertNotContains(response, "second@example.com")

    def test_anonymous_visitor_cannot_view_subscribers(self):
        response = self.client.get(reverse("admin:subscriptions_subscribers_changelist"))
        self.assertRedirects(
            response,
            f'{reverse("admin:login")}?next={reverse("admin:subscriptions_subscribers_changelist")}',
            fetch_redirect_response=False,
        )

    def test_subscriber_consent_details_are_visible_in_admin(self):
        user = get_user_model().objects.create_superuser(
            username="admin", password="test-password"
        )
        self.client.force_login(user)
        consent = ConsentText.objects.create(text="Example consent wording")
        subscriber = Subscribers.objects.create(
            email="reader@example.com", source="website", consent_text=consent
        )

        response = self.client.get(reverse("admin:subscriptions_subscribers_changelist"))
        self.assertContains(response, "website")
        self.assertContains(response, "Consent given at")
        response = self.client.get(
            reverse("admin:subscriptions_subscribers_change", args=[subscriber.pk])
        )
        self.assertContains(response, str(subscriber.uuid))
        self.assertContains(response, "Example consent wording")

        response = self.client.get(reverse("admin:subscriptions_consenttext_changelist"))
        self.assertContains(response, "Example consent wording")


class SubscriptionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.consent = ConsentText.objects.create(text="Consent line one.\r\nConsent line two.")
        self.url = reverse("subscription-submit")
        self.payload = {
            "email": "Visitor@Example.com",
            "source": "restaurant_website",
            "consent": True,
            "consent_text_id": self.consent.pk,
            "consent_text": "Consent line one.\nConsent line two.",
            "recaptchaToken": "test-token",
        }
        verification_patch = patch(
            "subscriptions.rest_api.validate_recaptcha",
            return_value=({"success": True}, 200),
        )
        self.verify_recaptcha = verification_patch.start()
        self.addCleanup(verification_patch.stop)

    def test_new_subscription_records_the_consented_text(self):
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True})
        subscriber = Subscribers.objects.get(email="visitor@example.com")
        self.assertEqual(subscriber.consent_text, self.consent)
        self.assertEqual(subscriber.source, "restaurant_website")
        self.assertIsNotNone(subscriber.consent_given_at)
        self.verify_recaptcha.assert_called_once()
        request = self.verify_recaptcha.call_args.args[0]
        self.assertEqual(request.data["recaptchaToken"], "test-token")
        self.assertEqual(
            self.verify_recaptcha.call_args.kwargs,
            {"expected_action": "subscription_submit"},
        )

    def test_existing_email_returns_same_success_without_changing_record(self):
        subscriber = Subscribers.objects.create(email="Visitor@Example.com", source="existing")
        Subscribers.objects.filter(pk=subscriber.pk).update(consent_given_at=None)

        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True})
        subscriber.refresh_from_db()
        self.assertEqual(Subscribers.objects.count(), 1)
        self.assertEqual(subscriber.source, "existing")
        self.assertIsNone(subscriber.consent_given_at)
        self.assertIsNone(subscriber.consent_text)

    def test_invalid_email_or_missing_consent_is_rejected(self):
        for changes in (
            {"email": "not-an-email"},
            {"email": ""},
            {"source": ""},
            {"source": None},
            {"source": "x" * 256},
            {"consent": False},
            {"consent": None},
            {"consent_text_id": 0},
            {"consent_text": ""},
            {"recaptchaToken": ""},
        ):
            with self.subTest(changes=changes):
                response = self.client.post(self.url, {**self.payload, **changes}, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertFalse(Subscribers.objects.exists())

        self.verify_recaptcha.assert_not_called()
        payload = {key: value for key, value in self.payload.items() if key != "source"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Subscribers.objects.exists())

    def test_rejected_recaptcha_does_not_create_subscription(self):
        self.verify_recaptcha.return_value = (
            {"success": False, "message": "Security verification failed."}, 403,
        )

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"error": "Security verification failed."})
        self.assertFalse(Subscribers.objects.exists())
        self.verify_recaptcha.assert_called_once()

    def test_outdated_or_missing_consent_text_is_rejected(self):
        self.consent.text = "Updated consent wording"
        self.consent.save()
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Subscribers.objects.exists())

        ConsentText.objects.all().delete()
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Subscribers.objects.exists())

    def test_newer_consent_version_requires_page_reload(self):
        ConsentText.objects.create(text="A newer consent version.")
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Subscribers.objects.exists())

    @override_settings(COMING_SOON_ARRIVAL_DATE="2027-01-10")
    def test_subscription_requires_a_valid_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.url, self.payload, format="json").status_code, 403)
        client.get(reverse("index_view"))
        token = client.cookies["csrftoken"].value
        response = client.post(self.url, self.payload, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)


class SubscriberMigrationTests(TransactionTestCase):
    def test_existing_subscribers_keep_unknown_consent_and_distinct_uuids(self):
        before = ("subscriptions", "0001_initial")
        after = ("subscriptions", "0002_consenttext_subscribers_consent_given_at_and_more")
        executor = MigrationExecutor(connection)
        executor.migrate([before])
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(
            [("subscriptions", "0003_default_consent_text")]
        ))

        old_model = executor.loader.project_state([before]).apps.get_model(
            "subscriptions", "Subscribers"
        )
        old_model.objects.create(email="first@example.com")
        old_model.objects.create(email="second@example.com")

        executor = MigrationExecutor(connection)
        executor.migrate([after])
        new_model = executor.loader.project_state([after]).apps.get_model(
            "subscriptions", "Subscribers"
        )
        subscribers = list(new_model.objects.order_by("email"))
        self.assertEqual(len(subscribers), 2)
        self.assertTrue(all(subscriber.consent_given_at is None for subscriber in subscribers))
        self.assertNotEqual(subscribers[0].uuid, subscribers[1].uuid)
        self.assertIsNotNone(new_model.objects.create(email="new@example.com").consent_given_at)

    def test_default_consent_migration_preserves_existing_versions(self):
        before = ("subscriptions", "0002_consenttext_subscribers_consent_given_at_and_more")
        after = ("subscriptions", "0003_default_consent_text")
        executor = MigrationExecutor(connection)
        executor.migrate([before])
        self.addCleanup(lambda: MigrationExecutor(connection).migrate([after]))
        model = executor.loader.project_state([before]).apps.get_model("subscriptions", "ConsentText")
        model.objects.all().delete()
        model.objects.create(text="Existing consent wording")

        MigrationExecutor(connection).migrate([after])
        self.assertEqual(list(model.objects.values_list("text", flat=True)), ["Existing consent wording"])

        MigrationExecutor(connection).migrate([before])
        model.objects.all().delete()
        MigrationExecutor(connection).migrate([after])
        self.assertEqual(model.objects.count(), 1)
        self.assertEqual(model.objects.get().text, model._meta.get_field("text").get_default())
