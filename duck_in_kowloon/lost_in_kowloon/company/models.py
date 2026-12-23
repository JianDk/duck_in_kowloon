from django.db import models
import uuid

# Create your models here.
class Company(models.Model):
    uuid = models.UUIDField(
        primary_key = False,
        default = uuid.uuid4,
        editable = False,
        help_text = "UUID of the company"
    )
    
    name = models.CharField(
        max_length = 50,
        help_text = "name of the company"
    )

    address_street = models.CharField(
        max_length = 50,
        help_text = "street address of the company"
    )
    
    address_street_number = models.CharField(
        max_length = 20,
        help_text = "street number of the company including floor e.g. ST TH"
    )
    
    address_post_code = models.CharField(
        max_length = 20,
        help_text = "post code of the company"
    )
    
    address_city = models.CharField(
        max_length = 50,
        help_text = "city of the company"
    )
    
    cvr = models.CharField(
        max_length = 20,
        help_text = "CVR number of the company"
    )
    
    def __str__(self):
        return self.name
    
class Restaurant(models.Model):
    uuid = models.UUIDField(
        primary_key = False,
        default = uuid.uuid4,
        help_text = "UUID of the restaurant"
    )
    
    name = models.CharField(
        max_length = 50,
        help_text = "name of the restaurant"
    )
    
    address_street = models.CharField(
        max_length = 50,
        help_text = "street address of the restaurant"
    )
    
    address_street_number = models.CharField(
        max_length = 20,
        help_text = "street number of the restaurant including floor e.g. ST TH"
    )
    
    address_post_code = models.CharField(
        max_length = 20,
        help_text = "post code of the restaurant"
    )
    
    address_city = models.CharField(
        max_length = 50,
        help_text = "city of the restaurant"
    )
    
    company = models.ForeignKey(
        Company,
        on_delete = models.CASCADE,
        related_name = "restaurants",
        help_text = "company that owns the restaurant"
    )
    
    is_active = models.BooleanField(
        default = True,
        help_text = "indicates whether the restaurant is active"
    )

    def __str__(self):
        return self.name