from django.shortcuts import render, redirect
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.password_validation import get_default_password_validators
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import PasswordResetConfirmView
from django.contrib.auth.views import INTERNAL_RESET_SESSION_TOKEN
from django.core.mail import send_mail
from django.http import HttpResponse
from django.utils.http import urlsafe_base64_encode
from django.utils.http import urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.utils import timezone
from django.views.decorators.cache import never_cache
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from .tokens import email_verification_token
from .models import EmailVerification, LoginAttempt

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION = timedelta(minutes=15)

class NumberValidator:
    def validate(self, password, user=None):
        if not any(char in "0123456789" for char in password):
            raise ValidationError(
                "Your password must contain at least one number."
            )

    def get_help_text(self):
        return "Your password must contain at least one number."


def register(request):
    if request.method == "POST":
        email = request.POST.get("email","").strip().lower()
        password = request.POST.get("password", "")

        try:
            validate_email(email)
        except ValidationError:
            return render(request, "register.html",  {
                "error": "Please use your gmail."
            })

        if not email.endswith("@gmail.com"):
            return render(request, "register.html",{
                "error": "Please use your gmail."
            })

        if User.objects.filter(username=email).exists():
            return render(request, "register.html",{
                "error" : "This email is already registered."
            })

        try:
            validate_password(password, user=User(username=email,email=email))
        except ValidationError as e:
            return render(request, "register.html",{
                "error": " ".join(e.messages)
            })

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            is_active=False
        )

        EmailVerification.objects.create(
            user=user,
            last_sent_at=timezone.now()
        )

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        verification_link = request.build_absolute_uri(
            f"/verify/{uid}/{token}/"
        )

        send_mail(
            "Kinoko Email Verification",
            f"Welcome to Kinoko!\n\n"
            f"Please verify your email by clicking the link below:\n"
            f"{verification_link}",
            None,
            [user.email]
        )

        return render(request, "register.html",{
            "success" : "Account created. Please verify your email."
        })

    return render(request, "register.html")

def verify_email(request, uid, token):

    try:
        user_id = urlsafe_base64_decode(uid).decode()
        user = User.objects.get(pk=user_id)

    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and not user.is_active:
        verification = EmailVerification.objects.filter(
            user=user,
            is_verified = False
        ).first()

        if verification is not None and email_verification_token.check_token(user, token):

            if request.method == "POST":
                with transaction.atomic():
                    updated = EmailVerification.objects.filter(
                        pk=verification.pk,
                        is_verified=False
                    ).update(is_verified=True)

                    if updated == 0:
                        return render(request, "register.html",{
                            "error": "This email has already been verified."
                        })

                    user.is_active = True
                    user.save(update_fields=["is_active"])

                return render(request, "register.html",{
                     "success": "Email verified successfully!"
                })

            return render(request, "verify_email.html")

    return render(request, "register.html",{
        "error": "Invalid or expired verification link."
    })

def resend_verification(request):
    if request.method == "POST":
        email = request.POST.get("email","").strip().lower()

        user = User.objects.filter(
            email=email,
            is_active=False
        ).first()

        if user is not None:
            verification = EmailVerification.objects.filter(
                user=user,
                is_verified=False
            ).first()

            if verification is not None:
                now = timezone.now()
                cooldown = timedelta(seconds=60)

                if verification.last_sent_at is not None:
                    if now - verification.last_sent_at < cooldown:
                        return render(request, "resend_verification.html",{
                            "success": "If your account is eligible, a verification email has been sent."
                        })
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = email_verification_token.make_token(user)

                verification_link = request.build_absolute_uri(
                    f"/verify/{uid}/{token}/"
                )

                updated = EmailVerification.objects.filter(
                    pk=verification.pk,
                    is_verified=False
                ).filter(
                    Q(last_sent_at__isnull=True) |
                    Q(last_sent_at__lte=now - cooldown)
                ).update(last_sent_at=now)

                if updated == 0:
                    return render(request, "resend_verification.html", {
                        "success": "If your account is eligible, a verification email has been sent."
                    })

                send_mail(
                    "Kinoko Email Verification",
                    f"Please verify your email:\n\n"
                    f"{verification_link}",
                    None,
                    [user.email]
                )
        return render(request, "resend_verification.html",{
            "success": "If your account is eligible, a verification email has been sent."
        })

    return render(request, "resend_verification.html")

@never_cache
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        account = User.objects.filter(
            username=email,
            is_active=True
        ).first()

        attempt = None

        if account is not None:
            attempt, created = LoginAttempt.objects.get_or_create(
                user=account
            )

            if attempt.locked_until is not None:
                if timezone.now() < attempt.locked_until:
                    return render(request, "index.html",{
                        "error":"Invalid email or password. Please try again later."
                    })

                attempt.failed_attempts = 0
                attempt.locked_until = None
                attempt.save(update_fields=["failed_attempts", "locked_until"])

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is not None:
            if attempt is not None:
                attempt.failed_attempts = 0
                attempt.locked_until = None
                attempt.save(update_fields=["failed_attempts", "locked_until"])
            login(request, user)
            return redirect("home")

        if attempt is not None:
            attempt.failed_attempts +=1

            if attempt.failed_attempts >= MAX_LOGIN_ATTEMPTS:
                attempt.locked_until = timezone.now() + LOCKOUT_DURATION

            attempt.save(update_fields=["failed_attempts", "locked_until"])


        return render(request, "index.html",{
            "error": "Invalid email or password."
        })

    return render(request, "index.html")

@never_cache
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("landing")

    return redirect("home")

@never_cache
def check_session(request):
    if request.user.is_authenticated:
        return HttpResponse(status=204)

    response = HttpResponse(status=200)
    response["HX-Redirect"] = "/"

    return response

@never_cache
def check_password(request):
    if request.method == "POST":
        password = request.POST.get(
            "new_password1",
            request.POST.get("password", "")
        )

        reset_uid = request.POST.get("reset_uid")

        if reset_uid:
            try:
                uid = urlsafe_base64_decode(reset_uid).decode()
                user = User.objects.get(pk=uid)
            except (ValueError, TypeError, OverflowError, User.DoesNotExist):
                return HttpResponse(status=400)

            token = request.session.get(INTERNAL_RESET_SESSION_TOKEN)

            if not token or not default_token_generator.check_token(user, token):
                return HttpResponse(status=403)

        elif request.user.is_authenticated:
            user = request.user
        else:
            email = request.POST.get("email", "").strip().lower()
            user = User(username=email, email=email)

        results = []

        for validator in get_default_password_validators():
            try:
                validator.validate(password, user)
                passed = True
            except ValidationError:
                passed = False

            results.append({
                "requirement": validator.get_help_text(),
                "passed": passed and bool(password)
            })

        return render(request, "password_requirements.html",{
            "results": results
        })

    return redirect("register")

@never_cache
def toggle_password(request):
    if request.method == "POST":
        field_name = request.POST.get("field_name", "password")

        allowed_fields = [
            "password",
            "old_password",
            "new_password1",
            "new_password2"
        ]

        if field_name not in allowed_fields:
            return HttpResponse(status=400)

        field_labels = {
            "password": "Password:",
            "old_password": "Current password:",
            "new_password1": "New password:",
            "new_password2": "Confirm new password:",
        }

        password = request.POST.get(field_name, "")
        visible = request.POST.get("visible") == "true"

        return render(request, "password_input.html", {
            "password": password,
            "visible": not visible,
            "registration": request.POST.get("registration") == "true",
            "field_name": field_name,
            "field_label": field_labels[field_name],
            "reset_uid": request.POST.get("reset_uid", "")
        })

    return redirect("register")

@never_cache
def check_password_match(request):
    if request.method == "POST":
        password = request.POST.get("new_password1", "")
        confirm_password = request.POST.get("new_password2", "")

        matched = bool(password) and password == confirm_password

        return render(request, "password_match.html",{
            "matched": matched
        })

    return redirect("password_change")

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if context.get("validlink"):
            context["reset_uid"] = self.kwargs["uidb64"]

        return context
    
    def form_valid(self, form):
        response = super().form_valid(form)

        LoginAttempt.objects.filter(user=form.user).update(
            failed_attempts=0,
            locked_until=None
        )

        return response
