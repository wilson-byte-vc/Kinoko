from django.shortcuts import render
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password


def register(request):
    if request.method == "POST":
        email = request.POST.get("email","").strip().lower()
        password = request.POST.get("password", "")

        try:
            validate_email(email)
        except ValidationError:
            return render(request, "accounts/register.html",  {
                "error": "Please use your MMU student email."
            })

        if not email.endswith("@student.mmu.edu.my"):
            return render(request, "accounts/register.html",{
                "error": "Please use your MMU student email."
            })

        if User.objects.filter(username=email).exists():
            return render(request, "accounts/register.html",{
                "error" : "This email is already registered."
            })

        try:
            validate_password(password, user=User(username=email,email=email))
        except ValidationError as e:
            return render(request, "accounts/register.html",{
                "error": " ".join(e.messages)
            })

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            is_active=False
        )

        return render(request, "accounts/register.html",{
            "success" : "Account created. Email verification required."
        })
    
    return render(request, "accounts/register.html")
