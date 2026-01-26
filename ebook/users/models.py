from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    # Standard AbstractUser has username, email, password, is_active, date_joined (created_at)
    # We need to ensure email is unique and strict adherence to ERD
    
    email = models.EmailField(unique=True)
    is_banned = models.BooleanField(default=False)
    # created_at is date_joined in AbstractUser, but we can alias or just use date_joined. 
    # ERD specifies created_at timestamp.
    created_at = models.DateTimeField(auto_now_add=True)
    banned_until = models.DateTimeField(null=True, blank=True)
    ban_reason = models.TextField(null=True, blank=True)
    
    # Profile Enhancements
    bio = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    last_banned_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.username

class FakeEmail(models.Model):
    """Store fake emails for testing password reset"""
    to_email = models.EmailField()
    subject = models.CharField(max_length=255)
    body = models.TextField()
    html_body = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.subject} to {self.to_email}"
