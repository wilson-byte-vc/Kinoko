from django.conf import settings
from django.db import models


# One row per student: what they filled in on the first-time setup page.
# Saved in the database, so it stays after logging out (the old session version didn't).
class Profile(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not', 'Prefer not to say'),
    ]

    # Links this profile to the login account (the email + password from registering).
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')

    username = models.CharField(max_length=30, unique=True)  # can be edited
    date_of_birth = models.DateField()                       # fixed after setup
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)  # fixed after setup

    bio = models.CharField(max_length=500, blank=True)       # can be edited
    picture = models.TextField(blank=True)                   # small JPEG kept as text, can be changed

    # Photo of the student ID. Raw JPEG bytes. No page shows it or links to it.
    student_id_photo = models.BinaryField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username
