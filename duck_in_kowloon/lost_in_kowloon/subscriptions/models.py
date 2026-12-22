from django.db import models
import uuid

# Create your models here.
CONSENT_TEXT_DEFAULT = '''I consent to receiving emails from Duck In Kowloon (Yue Yuan ApS) containing news, information about the restaurant's opening, menus, events and special offers.

I can withdraw my consent at any time using the unsubscribe link in every email. For more information about how my personal data is processed, please read the Privacy Policy.
'''

class ConsentText(models.Model):
    text = models.TextField(
        default = CONSENT_TEXT_DEFAULT
    )
    
    consent_created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text
    
class Subscribers(models.Model):
    uuid = models.UUIDField(
        primary_key=False, 
        default=uuid.uuid4, 
        editable=False
    )
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(
        max_length=255, 
        blank=True, 
        null=True
    )
    consent_given_at = models.DateTimeField(auto_now_add=True, null=True)
    consent_text = models.ForeignKey(
        ConsentText,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    
    def __str__(self):
        return self.email