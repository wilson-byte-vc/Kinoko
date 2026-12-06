from django.shortcuts import render
from django.contrib.auth.decorators import login_required

def index(request):
    return render(request, 'index.html')

@login_required(login_url="landing")
def home(request):
    return render(request, 'home.html')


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