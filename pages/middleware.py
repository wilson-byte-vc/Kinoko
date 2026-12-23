from django.shortcuts import redirect

from .models import Profile

# Pages a logged-in student may open even before the setup is done.
ALLOWED_PREFIXES = (
    '/profile/setup/',
    '/profile/check-username/',
    '/logout/',
    '/admin/',
    '/static/',
    '/media/',          # uploaded ID photos (Wilson's admin preview)
    '/check-session/',  # every page asks this in the background (Yuji's logout check)
)


# Runs on every request. If someone is logged in but hasn't done the first-time
# profile setup, send them to the setup page, whatever page they asked for.
class ProfileSetupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.path.startswith(ALLOWED_PREFIXES):
            if not Profile.objects.filter(user=request.user).exists():
                return redirect('profile_setup')
        return self.get_response(request)
