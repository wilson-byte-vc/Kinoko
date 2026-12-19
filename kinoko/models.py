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


# For the Student ID photo Verification
class StudentVerification(models.Model):
    """One row per student: the ID they gave and whether an admin approved it."""

    # The three states an application can be in. The first value is what is stored
    # in the database, the second is the label people see in the admin.
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    # Which account this belongs to. OneToOne = one account has at most one verification row.
    # CASCADE = if the account is deleted, this row is deleted with it.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # The ID number typed at sign-up. unique=True stops two accounts using the same ID.
    student_id = models.CharField(max_length=10, unique=True)

    # The photo of the card. upload_to is the folder inside media/ it is saved to.
    # (ImageField needs the Pillow library, which is already in your requirements.txt.)
    id_photo = models.ImageField(upload_to="id_cards/")

    # Starts as "pending" until an admin changes it.
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    # auto_now_add fills in the time by itself the moment the row is first created.
    submitted_at = models.DateTimeField(auto_now_add=True)

    # Filled in when an admin approves or rejects. null=True lets them be empty until then.
    reviewed_at = models.DateTimeField(null=True, blank=True)