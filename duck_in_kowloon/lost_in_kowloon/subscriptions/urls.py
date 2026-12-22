from django.urls import path

from .rest_api import SubscriptionView


urlpatterns = [
    path("api/subscriptions/", SubscriptionView.as_view(), name="subscription-submit"),
]
