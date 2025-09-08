from django.db import models
from django.utils import timezone
import uuid

class ShortURL(models.Model):
    shortcode = models.CharField(max_length=64, unique=True, db_index=True)
    original_url = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    expiry = models.DateTimeField()
    validity_minutes = models.IntegerField(default=30)

    def is_expired(self):
        return timezone.now() > self.expiry

    def __str__(self):
        return f"{self.shortcode} -> {self.original_url}"


class Click(models.Model):
    shorturl = models.ForeignKey(ShortURL, related_name="clicks", on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)
    referer = models.CharField(max_length=1024, null=True, blank=True)
    user_agent = models.CharField(max_length=1024, null=True, blank=True)
    ip = models.CharField(max_length=64, null=True, blank=True)
    geo = models.CharField(max_length=128, null=True, blank=True)

    def __str__(self):
        return f"Click {self.shorturl.shortcode} at {self.timestamp}"
