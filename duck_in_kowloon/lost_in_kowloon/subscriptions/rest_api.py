from django.shortcuts import render
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.recaptcha.recaptcha_validation import validate_recaptcha

from .models import ConsentText, Subscribers
from .serializers import SubscriptionSerializer


@method_decorator(csrf_protect, name="dispatch")
class SubscriptionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]
    renderer_classes = [JSONRenderer]

    def post(self, request, *args, **kwargs):
        serializer = SubscriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"fieldErrors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        values = serializer.validated_data
        verification, verification_status = validate_recaptcha(
            request, expected_action="subscription_submit"
        )
        if verification.get("success") is not True:
            return Response(
                {"error": verification["message"]},
                status=verification_status,
            )

        email = values["email"].lower()
        with transaction.atomic():
            consent = ConsentText.objects.select_for_update().order_by(
                "-consent_created_at", "-pk"
            ).first()
            if consent is None:
                return Response(
                    {"error": "Newsletter signup is temporarily unavailable."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            consent_text = consent.text.replace("\r\n", "\n").replace("\r", "\n")
            if consent.pk != values["consent_text_id"] or consent_text != values["consent_text"]:
                return Response(
                    {"error": "The consent information has changed. Please reload the page."},
                    status=status.HTTP_409_CONFLICT,
                )

            if not Subscribers.objects.filter(email__iexact=email).exists():
                Subscribers.objects.get_or_create(
                    email=email,
                    defaults={"source": values["source"], "consent_text": consent},
                )

        return Response({"success": True})
