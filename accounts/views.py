from django.shortcuts import render
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

def register(request):
    if request.method == "POST":
        email = request.POST.get("email","").strip().lower()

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
        return render(request, "accounts/register.html",{
            "success" : "Valid MMU email address!"
        })

    
    return render(request, "accounts/register.html")
