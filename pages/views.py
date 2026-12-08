from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from datetime import date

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
    # Sample data for now. Later this comes from what the user saves.
    profile_data = {
        'display_name': 'Hana S.',
        'date_of_birth': date(2004, 8, 21),
        'bio': 'Year 2 Computer Science student at MMU.',
    }
    return render(request, 'profile.html', {'profile': profile_data})