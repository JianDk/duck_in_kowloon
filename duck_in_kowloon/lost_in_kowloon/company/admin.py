from django.contrib import admin
from .models import Company, Restaurant


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "cvr", "address_city", "uuid")
    search_fields = ("name", "cvr", "address_city", "address_post_code")
    ordering = ("name",)
    readonly_fields = ("uuid",)


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "address_city", "is_active", "uuid")
    list_display_links = ("name",)
    list_editable = ("is_active",)
    list_filter = ("is_active", "company")
    search_fields = ("name", "company__name", "address_city", "address_post_code")
    ordering = ("company__name", "name")
    readonly_fields = ("uuid",)
