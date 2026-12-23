from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo
from xml.etree import ElementTree

from django.contrib.staticfiles import finders
from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from company.models import Company, Restaurant
from subscriptions.models import ConsentText
from .views import JOURNEY_START, duck_position


@override_settings(COMING_SOON_ARRIVAL_DATE="2027-01-10", RECAPTCHA_SITE_KEY="test-site-key")
class ComingSoonTests(TestCase):
    def test_journey_positions_and_clamping(self):
        arrival = datetime(2027, 1, 10, tzinfo=ZoneInfo("Europe/Copenhagen"))
        midpoint = JOURNEY_START + (arrival - JOURNEY_START) / 2
        departure = datetime(2026, 12, 20, tzinfo=ZoneInfo("Europe/Copenhagen"))
        self.assertEqual(JOURNEY_START, departure)
        self.assertEqual(duck_position(JOURNEY_START - timedelta(days=1)), ("817.00", "188.00"))
        self.assertEqual(duck_position(JOURNEY_START), ("817.00", "188.00"))
        self.assertNotEqual(duck_position(departure + timedelta(days=1)), ("817.00", "188.00"))
        self.assertEqual(duck_position(midpoint), ("683.00", "75.75"))
        self.assertEqual(duck_position(arrival), ("535.00", "95.00"))
        self.assertEqual(duck_position(arrival + timedelta(days=1)), ("535.00", "95.00"))

    @patch("index.views.timezone.now")
    def test_homepage_is_public_and_does_not_disclose_date(self, now):
        now.return_value = datetime(2026, 12, 25, tzinfo=timezone.utc)
        response = self.client.get(reverse("index_view"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "coming_soon.html")
        self.assertTemplateUsed(response, "footer.html")
        self.assertContains(response, '<link rel="stylesheet" href="/static/tailwindcss/styles.css">', html=True)
        self.assertContains(response, 'href="mailto:kontakt@duckin.dk"')
        self.assertContains(response, 'aria-label="Call us"')
        self.assertContains(response, 'aria-label="Contact us"')
        self.assertContains(response, 'href="tel:')
        self.assertContains(response, "Opening in January")
        self.assertContains(response, "From Kowloon to Copenhagen")
        self.assertContains(response, "The duck has left Kowloon.")
        self.assertContains(response, "Let's get lost!")
        self.assertContains(response, 'M817 188 Q690 10 535 95')
        self.assertContains(response, '/static/images/kowloon_duck_icon.png')
        self.assertContains(response, '<link rel="icon" type="image/png" href="/static/images/favicon-32x32.png">', html=True)
        self.assertNotContains(response, "2027-01-10")
        self.assertNotContains(response, "2026-12-20")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_base_template_uses_existing_favicon(self):
        self.assertIsNotNone(finders.find("images/favicon-32x32.png"))
        html = render_to_string("baseTemplate.html", {"title": "Duck In Kowloon"})
        self.assertInHTML(
            '<link rel="icon" type="image/png" href="/static/images/favicon-32x32.png">',
            html,
        )
        self.assertIn("<title>Duck In Kowloon</title>", html)

    def test_footer_links_to_public_privacy_policy(self):
        response = self.client.get(reverse("index_view"))
        self.assertContains(response, f'href="{reverse("privacy")}"')

        response = self.client.get(reverse("privacy"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "privacy.html")
        self.assertTemplateUsed(response, "baseTemplate.html")
        self.assertContains(response, "<title>Privatlivspolitik | Duck In Kowloon</title>", html=True)
        self.assertContains(response, "Privatlivspolitik – Duck In Kowloon")

    def test_business_details_come_from_company_and_restaurant_models(self):
        company = Company.objects.create(
            name="Example Company",
            address_street="Company Street",
            address_street_number="2",
            address_post_code="1000",
            address_city="Copenhagen",
            cvr="12345678",
        )
        restaurant = Restaurant.objects.create(
            name="Example Restaurant",
            address_street="Restaurant Street",
            address_street_number="42",
            address_post_code="2000",
            address_city="Copenhagen",
            company=company,
        )

        privacy_response = self.client.get(reverse("privacy"))
        self.assertContains(privacy_response, "Example Company")
        self.assertContains(privacy_response, "12345678")
        self.assertContains(privacy_response, "Company Street 2")
        self.assertContains(privacy_response, "Example Restaurant")
        self.assertContains(privacy_response, "Restaurant Street 42")

        homepage_response = self.client.get(reverse("index_view"))
        self.assertContains(homepage_response, "Example Restaurant")
        self.assertContains(homepage_response, "Restaurant Street 42")
        self.assertContains(homepage_response, "CVR: 12345678")

        location_html = render_to_string(
            "location.html",
            {"restaurant": restaurant},
        )
        self.assertIn("Restaurant Street 42", location_html)
        self.assertIn("Restaurant%20Street%2042", location_html)

    def test_newsletter_signup_shows_current_consent(self):
        response = self.client.get(reverse("index_view"))
        self.assertContains(response, 'id="newsletter-email" name="email" type="email"')
        self.assertContains(response, 'id="newsletter-consent" name="newsletter_consent" type="checkbox" required')
        self.assertContains(response, 'action="/api/subscriptions/"')
        self.assertContains(response, 'data-recaptcha-site-key="test-site-key"')
        self.assertContains(response, 'enterprise.js?render=test-site-key')
        self.assertContains(response, 'src="/static/js/newsletter.js"')
        self.assertContains(response, escape(response.context["newsletter_consent"].text))
        html = response.content.decode()
        self.assertLess(html.index('class="newsletter"'), html.index("<footer"))

    def test_newsletter_signup_is_unavailable_without_consent_text(self):
        ConsentText.objects.all().delete()
        response = self.client.get(reverse("index_view"))
        self.assertContains(response, "Newsletter signup is temporarily unavailable.")
        self.assertNotContains(response, 'id="newsletter-form"')

    def test_invalid_or_missing_arrival_date_is_reported(self):
        for value in ("", "not-a-date", "2026-12-20"):
            with self.subTest(value=value), override_settings(COMING_SOON_ARRIVAL_DATE=value):
                with self.assertRaises(ImproperlyConfigured):
                    duck_position(JOURNEY_START)

    def test_map_centers_route_and_keeps_duck_visible(self):
        response = self.client.get(reverse("index_view"))
        html = response.content.decode()
        svg = ElementTree.fromstring(html[html.index("<svg"):html.index("</svg>") + 6])
        left, top, width, height = map(float, svg.attrib["viewBox"].split())
        arrival = datetime(2027, 1, 10, tzinfo=ZoneInfo("Europe/Copenhagen"))

        self.assertGreater(left, (180 - 12.21) * 1000 / 360)
        self.assertAlmostEqual(left + width / 2, (817 + 535) / 2, delta=1)
        for step in range(101):
            now = JOURNEY_START + (arrival - JOURNEY_START) * step / 100
            x, y = map(float, duck_position(now))
            self.assertGreaterEqual(x - 41, left)
            self.assertLessEqual(x + 41, left + width)
            self.assertGreaterEqual(y - 71, top)
            self.assertLessEqual(y + 11, top + height)
