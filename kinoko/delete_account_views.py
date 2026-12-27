from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from .models import StudentVerification
import logging

logger = logging.getLogger(__name__)

@login_required
@require_http_methods(["GET", "POST"])
def delete_account(request):
    if request.method == "GET":
        return render(request, "delete_account.html")
    user = request.user

    password = request.POST.get("password", "")

    if not user.check_password(password):
        return render(request, "delete_account.html", {
            "error": "Incorrect password. Please try again."
        })

    verification = StudentVerification.objects.filter(user=user).first()

    photo_name = None
    photo_storage = None

    if verification and verification.id_photo:
        photo_name = verification.id_photo.name
        photo_storage = verification.id_photo.storage

    user.delete()

    if photo_name:
        try:
            photo_storage.delete(photo_name)
        except Exception:
            logger.exception(
                "Failed to delete student ID photo for delete account."
            )

    logout(request)

    return redirect("landing")