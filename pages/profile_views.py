import secrets
import smtplib

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import (
    PasswordCodeForm,
    PasswordStartForm,
    ProfileEditForm,
    ProfileSetupForm,
    check_username,
)
from .models import Profile

CODE_MINUTES = 10      # how long the emailed code works
MAX_CODE_TRIES = 5     # wrong guesses allowed before the code is thrown away
RESEND_SECONDS = 60    # wait this long before asking for another code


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
        form = ProfileSetupForm(request.POST, request.FILES)  # FILES holds the ID photo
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
        'pw_step': 'start',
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
    return render(request, 'profile.html', {'profile': profile, 'form': form, 'pw_step': 'start'})


# ====================== changing the password ======================
# Step 1: current password + new password. Step 2: the 6-digit code we email to them.
# Nothing changes until the right code is typed in.

def password_box(request, step, **extra):
    return render(request, 'profile_password.html', {'pw_step': step, 'minutes': CODE_MINUTES, **extra})


@login_required(login_url="landing")
def password_change(request):
    if not request.headers.get('HX-Request'):  # this page is only a piece of the profile page
        return redirect('profile')

    if request.method != 'POST':
        return password_box(request, 'form', form=PasswordStartForm())

    form = PasswordStartForm(request.POST)
    if not form.is_valid():
        return password_box(request, 'form', form=PasswordStartForm(), error="Fill in all three boxes.")
    data = form.cleaned_data
    user = request.user

    pending = request.session.get('pw_change')
    error = None
    if not user.check_password(data['current_password']):
        error = "Your current password is wrong."
    elif data['new_password'] != data['confirm_password']:
        error = "The two new passwords don't match."
    elif not user.email:
        error = "This account has no email, so we can't send a code."
    elif pending and timezone.now().timestamp() - pending['sent'] < RESEND_SECONDS:
        error = "A code was just sent. Wait a minute before asking for another."
    else:
        try:
            validate_password(data['new_password'], user=user)
        except ValidationError as problem:
            error = ' '.join(problem.messages)
    if error:
        return password_box(request, 'form', form=PasswordStartForm(), error=error)

    code = f"{secrets.randbelow(10 ** 6):06d}"
    try:
        send_mail(
            "Kinoko password change code",
            f"Your code is {code}\n\n"
            f"It works for {CODE_MINUTES} minutes. If you didn't ask to change your password, ignore this email.",
            None,
            [user.email],
        )
    except (OSError, smtplib.SMTPException):
        return password_box(request, 'form', form=PasswordStartForm(), error="Couldn't send the email. Try again later.")

    # Keep only scrambled (hashed) versions, never the real password or the real code.
    request.session['pw_change'] = {
        'new_hash': make_password(data['new_password']),
        'code_hash': make_password(code),
        'sent': timezone.now().timestamp(),
        'tries': 0,
    }
    return password_box(request, 'code', form=PasswordCodeForm())


@login_required(login_url="landing")
@require_POST
def password_confirm(request):
    pending = request.session.get('pw_change')
    if pending is None:
        return password_box(request, 'form', form=PasswordStartForm(), error="Nothing to confirm. Start again.")

    if timezone.now().timestamp() - pending['sent'] > CODE_MINUTES * 60:
        del request.session['pw_change']
        return password_box(request, 'form', form=PasswordStartForm(), error="That code expired. Start again.")

    form = PasswordCodeForm(request.POST)
    if not form.is_valid():
        return password_box(request, 'code', form=PasswordCodeForm(), error="Type the 6-digit code.")

    pending['tries'] += 1
    if not check_password(form.cleaned_data['code'], pending['code_hash']):
        if pending['tries'] >= MAX_CODE_TRIES:
            del request.session['pw_change']
            return password_box(request, 'form', form=PasswordStartForm(), error="Too many wrong codes. Start again.")
        request.session['pw_change'] = pending  # assign it back so Django saves the new count
        return password_box(request, 'code', form=PasswordCodeForm(), error="That code is wrong.")

    user = request.user
    user.password = pending['new_hash']
    user.save(update_fields=['password'])
    update_session_auth_hash(request, user)  # keeps this browser logged in; other devices get logged out
    del request.session['pw_change']
    return password_box(request, 'done')
