from django.db import models
from django.conf import settings

class EmailVerification(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    is_verified = models.BooleanField(default=False)