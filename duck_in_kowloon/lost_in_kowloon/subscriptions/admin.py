from django.contrib import admin
from django.utils.text import Truncator

from .models import ConsentText, Subscribers


@admin.register(Subscribers)
class SubscribersAdmin(admin.ModelAdmin):
    list_display = ("email", "source", "subscribed_at", "consent_given_at")
    search_fields = ("email",)
    ordering = ("-subscribed_at",)
    readonly_fields = ("uuid", "subscribed_at", "consent_given_at")


@admin.register(ConsentText)
class ConsentTextAdmin(admin.ModelAdmin):
    list_display = ("text_preview", "consent_created_at")
    search_fields = ("text",)
    ordering = ("-consent_created_at",)
    readonly_fields = ("consent_created_at",)

    @admin.display(description="Consent text")
    def text_preview(self, obj):
        return Truncator(obj.text).chars(80)
