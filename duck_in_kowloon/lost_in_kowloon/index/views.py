from datetime import date, datetime, time, timezone as datetime_timezone
from zoneinfo import ZoneInfo

from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache

from subscriptions.models import ConsentText
from company.models import Company, Restaurant
from .forms import ContactForm
from .models import Dish


JOURNEY_START = datetime(2026, 12, 20, tzinfo=ZoneInfo("Europe/Copenhagen"))


def duck_position(now):
    try:
        arrival_date = date.fromisoformat(settings.COMING_SOON_ARRIVAL_DATE)
    except (TypeError, ValueError):
        raise ImproperlyConfigured(
            "COMING_SOON_ARRIVAL_DATE must be set to a date in YYYY-MM-DD format."
        ) from None

    arrival = datetime.combine(arrival_date, time.min, tzinfo=JOURNEY_START.tzinfo)
    start_utc = JOURNEY_START.astimezone(datetime_timezone.utc)
    arrival_utc = arrival.astimezone(datetime_timezone.utc)
    if arrival_utc <= start_utc:
        raise ImproperlyConfigured(
            "COMING_SOON_ARRIVAL_DATE must be after the journey start."
        )

    elapsed = (now.astimezone(datetime_timezone.utc) - start_utc).total_seconds()
    duration = (arrival_utc - start_utc).total_seconds()
    progress = max(0.0, min(1.0, elapsed / duration))

    # Follow the same quadratic curve drawn on the map, from right to left.
    remaining = 1 - progress
    x = remaining ** 2 * 817 + 2 * remaining * progress * 690 + progress ** 2 * 535
    y = remaining ** 2 * 188 + 2 * remaining * progress * 10 + progress ** 2 * 95
    return f"{x:.2f}", f"{y:.2f}"


class IndexView(View):
    def get(self, request, *args, **kwargs):
        context = {
            "title": "Duck In Kowloon | Hong Kong Roasted Duck in Copenhagen",
            "restaurant": Restaurant.objects.first(),
        }
        return render(
            request=request,
            template_name="index.html",
            context=context,
        )


class ComingSoonView(View):
    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        duck_x, duck_y = duck_position(timezone.now())
        return render(
            request,
            "coming_soon.html",
            {
                "duck_x": duck_x,
                "duck_y": duck_y,
                "recaptcha_site_key": settings.RECAPTCHA_SITE_KEY,
                "newsletter_consent": ConsentText.objects.order_by(
                    "-consent_created_at", "-pk"
                ).first(),
                "restaurant": Restaurant.objects.first(),
            },
        )


class PrivacyPolicyView(View):
    def get(self, request, *args, **kwargs):
        return render(
            request,
            "privacy.html",
            {
                "company": Company.objects.first(),
                "restaurant": Restaurant.objects.first(),
            },
        )
