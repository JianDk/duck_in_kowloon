from django.urls import path
from django.views.generic import TemplateView
from .views import (
    ComingSoonView,
    IndexView,
)

urlpatterns = [
    path("", ComingSoonView.as_view(), name="index_view"),
    path(
        "privacy/",
        TemplateView.as_view(template_name="privacy.html"),
        name="privacy",
    ),
]