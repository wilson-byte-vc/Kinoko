from django.db import models
from django.db.models.functions import Least, Greatest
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

    # Which admin made the decision. SET_NULL = if that admin account is deleted,
    # keep this row and just clear the field. related_name is needed because this table
    # points at the user table twice, and each link needs its own name.
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_verifications",
    )

    # How one row is shown as text (for example in the admin list): "1231234567 (Pending)"
    def __str__(self):
        return f"{self.student_id} ({self.get_status_display()})"



class FriendRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    ]

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_friend_requests",
    )

    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="receieved_friend_requests",
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Least("sender", "receiver"),
                Greatest("sender", "receiver"),
                name="unique_friend_request"
            ),
            models.CheckConstraint(

condition=~models.Q(sender=models.F("receiver")
),

name="prevent_self_friend_request"
            ),
        ]

    def __str__(self):
        return f"{self.sender} -> {self.receiver} ({self.status})"



# One problem a student sends from More > Report a problem
class ProblemReport(models.Model):
    # The choices in the drop-down: (value saved in the database, text the student sees)
    class Category(models.TextChoices):
        BUG = "bug", "Something is broken"
        ACCOUNT = "account", "Account or login"
        SAFETY = "safety", "Safety or another student"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"

    # Who sent it. SET_NULL keeps the report even if that account is deleted later.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="problem_reports",
    )
    category = models.CharField(max_length=10, choices=Category.choices)
    # max_length on a TextField is only checked by forms (it limits the text box), not by the database
    message = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

   # Filled in when an admin marks the report resolved
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_problem_reports",
    )

    def __str__(self):
        return f"{self.get_category_display()} ({self.get_status_display()})"



class BlockedUser(models.Model):
    blocker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blocks_created",
    )

    blocked = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blocks_received",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["blocker", "blocked"],
                name="unique_user_block",
            ),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")),
                name="prevent_self_block",
            ),
        ]

    def __str__(self):
        return f"Block #{self.pk}"