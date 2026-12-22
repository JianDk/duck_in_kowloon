from rest_framework import serializers


class SubscriptionSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    source = serializers.CharField(max_length=255)
    consent = serializers.BooleanField()
    consent_text_id = serializers.IntegerField(min_value=1)
    consent_text = serializers.CharField(trim_whitespace=False)
    recaptchaToken = serializers.CharField(write_only=True)

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("Please agree to receive the newsletter.")
        return value
