import secrets
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse


class Clinic(models.Model):
    """Represents a clinic with unique code for identification."""
    name = models.CharField(max_length=200)
    clinic_code = models.CharField(max_length=32, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.clinic_code:
            self.clinic_code = secrets.token_urlsafe(16)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']


class UserProfile(models.Model):
    """Links users to their clinic for access control."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} - {self.clinic.name}"

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'


class FollowUp(models.Model):
    """Represents a patient follow-up with public access token."""
    
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('done', 'Done'),
    ]
    
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    patient_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default='en')
    notes = models.TextField(blank=True)
    due_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    public_token = models.CharField(max_length=64, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.public_token:
            self.public_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    def get_public_url(self):
        """Returns the full public URL for this follow-up."""
        return reverse('public_followup', kwargs={'public_token': self.public_token})

    def __str__(self):
        return f"{self.patient_name} - {self.due_date}"

    class Meta:
        ordering = ['-due_date']
        verbose_name = 'Follow-Up'
        verbose_name_plural = 'Follow-Ups'


class PublicViewLog(models.Model):
    """Logs public page views for analytics."""
    followup = models.ForeignKey(FollowUp, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)
    user_agent = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"{self.followup} - {self.viewed_at}"

    class Meta:
        ordering = ['-viewed_at']
        verbose_name = 'Public View Log'
        verbose_name_plural = 'Public View Logs'
