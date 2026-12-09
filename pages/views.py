from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from datetime import date
from .forms import ProfileForm

def index(request):
    return render(request, 'index.html')

@login_required(login_url="landing")
def home(request):
    # Sample data. Later this comes from the database.
    stories = [
        {'name': 'Mika', 'seen': False},
        {'name': 'Hana', 'seen': False},
        {'name': 'Arif', 'seen': False},
        {'name': 'Sofia', 'seen': True},
        {'name': 'Daniel', 'seen': True},
        {'name': 'Aisyah', 'seen': True},
        {'name': 'Jun', 'seen': True},
    ]
    return render(request, 'home.html', {'stories': stories})

@login_required(login_url="landing")
def reels(request):
    return render(request, 'reels.html')

@login_required(login_url="landing")
def messages(request):
    return render(request, 'messages.html')

@login_required(login_url="landing")
def search(request):
    return render(request, 'search.html')

@login_required(login_url="landing")
def notifications(request):
    return render(request, 'notifications.html')

@login_required(login_url="landing")
def create(request):
    return render(request, 'create.html')

@login_required(login_url="landing")
def more(request):
    return render(request, 'more.html')

@login_required(login_url="landing")
def profile(request):
    # What was saved before (empty the first time). Logging out erases it.
    saved = request.session.get('profile', {})

    if request.method == 'POST':  # the Save button was pressed
        form = ProfileForm(request.POST, request.FILES)  # FILES holds the picture
        if form.is_valid():
            dob = form.cleaned_data['date_of_birth']

            # Keep the old picture unless a new one was chosen or "Remove" was ticked.
            picture = saved.get('picture', '')
            if form.cleaned_data['remove_picture']:
                picture = ''
            if form.cleaned_data['picture']:
                picture = form.cleaned_data['picture']

            request.session['profile'] = {
                'picture': picture,
                'display_name': form.cleaned_data['display_name'],
                # The session can't hold a date, so keep it as text.
                'date_of_birth': dob.isoformat() if dob else '',
                'bio': form.cleaned_data['bio'],
            }
            return redirect('profile')
    else:  # just opening the page: fill the form with what was saved
        form = ProfileForm(initial=saved)

    # Turn the date text back into a date so the page can format it.
    profile_data = dict(saved)
    if saved.get('date_of_birth'):
        profile_data['date_of_birth'] = date.fromisoformat(saved['date_of_birth'])

    return render(request, 'profile.html', {'profile': profile_data, 'form': form})