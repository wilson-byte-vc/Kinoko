from django.db import models
from django.conf import settings

class EmailVerification(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    is_verified = models.BooleanField(default=False)
    last_sent_at = models.DateTimeField(null=True, blank=True)

class LoginAttempt(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    failed_attempts = models.PositiveBigIntegerField(default=0)

    locked_until = models.DateTimeField(
        null=True,
        blank=True
    )