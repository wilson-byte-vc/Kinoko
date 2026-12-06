from django.shortcuts import render

def index(request):
    return render(request, 'index.html')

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

def reels(request):
    return render(request, 'reels.html')


def messages(request):
    return render(request, 'messages.html')


def search(request):
    return render(request, 'search.html')


def notifications(request):
    return render(request, 'notifications.html')


def create(request):
    return render(request, 'create.html')


def more(request):
    return render(request, 'more.html')

def profile(request):
    return render(request, 'profile.html')