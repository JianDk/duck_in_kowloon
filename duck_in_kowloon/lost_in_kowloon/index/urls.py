from django.urls import path
from .views import (
    ComingSoonView,
    IndexView,
    PrivacyPolicyView,
)

urlpatterns = [
    path("", ComingSoonView.as_view(), name="index_view"),
    path(
        "privacy/",
        PrivacyPolicyView.as_view(),
        name="privacy",
    ),
]