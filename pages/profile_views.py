from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import (
    ProfileEditForm,
    ProfileSetupForm,
    check_username,
)
from .models import Profile


# The signed-in student's profile, or None if they haven't done the setup yet.
def get_profile(request):
    return Profile.objects.filter(user=request.user).first()


# ====================== first-time setup ======================

@never_cache
@login_required(login_url="landing")
def profile_setup(request):
    if get_profile(request):  # already set up: date of birth and gender are fixed, so no second go
        return redirect('profile')

    if request.method == 'POST':
        form = ProfileSetupForm(request.POST)  # no request.FILES: the ID photo must come from the camera
        if form.is_valid():
            try:
                with transaction.atomic():
                    Profile.objects.create(
                        user=request.user,
                        username=form.cleaned_data['username'],
                        date_of_birth=form.cleaned_data['date_of_birth'],
                        gender=form.cleaned_data['gender'],
                        student_id_photo=form.cleaned_data['student_id'],
                    )
            except IntegrityError:
                # Two ways to land here: the username was taken a moment ago, or Save was pressed twice.
                if get_profile(request):
                    return redirect('profile')
                form.add_error('username', 'That username is already taken.')
            else:
                return redirect('home')
    else:
        form = ProfileSetupForm()

    return render(request, 'profile_setup.html', {'form': form})


# HTMX calls this while someone types a username. It sends back one line of text.
@login_required(login_url="landing")
def username_status(request):
    try:
        check_username(request.GET.get('username', ''), own_profile=get_profile(request))
    except ValidationError as error:
        return HttpResponse('✗ ' + error.messages[0])
    return HttpResponse('✓ Available')


# ====================== the owner's own profile ======================

@never_cache
@login_required(login_url="landing")
def profile(request):
    profile = get_profile(request)
    if profile is None:
        return redirect('profile_setup')
    return render(request, 'profile.html', {
        'profile': profile,
        'form': ProfileEditForm(profile=profile),
    })


# Saves the edit form. HTMX asks for the profile card only; a normal form submit goes back to the page.
@login_required(login_url="landing")
@require_POST
def profile_edit(request):
    profile = get_profile(request)
    if profile is None:
        return redirect('profile_setup')

    form = ProfileEditForm(request.POST, request.FILES, profile=profile)
    saved = False
    if form.is_valid():
        profile.username = form.cleaned_data['username']
        profile.bio = form.cleaned_data['bio']
        if form.cleaned_data['remove_picture']:
            profile.picture = ''
        if form.cleaned_data['picture']:  # a new picture wins over "remove"
            profile.picture = form.cleaned_data['picture']
        try:
            # Only these three are saved. Date of birth and gender can't be touched from here.
            profile.save(update_fields=['username', 'bio', 'picture'])
            saved = True
        except IntegrityError:
            profile.refresh_from_db()
            form.add_error('username', 'That username is already taken.')

    if saved:
        form = ProfileEditForm(profile=profile)  # a fresh form showing what was just saved

    if request.headers.get('HX-Request'):
        return render(request, 'profile_card.html', {'profile': profile, 'form': form, 'saved': saved})
    if saved:
        return redirect('profile')
    return render(request, 'profile.html', {'profile': profile, 'form': form})
