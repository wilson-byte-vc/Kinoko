from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from kinoko.models import FriendRequest
from django.db.models import Q
from django.views.decorators.cache import never_cache
from django.utils import timezone
from datetime import timedelta
from django.http import Http404
from datetime import date
from .forms import ProfileForm

@never_cache
def index(request):
    return render(request, 'index.html')


# Sample posts. Later these come from the database.
# This sits at the top level of the file (no indent), so every view can see it.
POSTS = [
    {
        'id': 1,
        'author': 'Hana Lim',
        'club': 'Badminton Club',
        'time': '2 hours ago',
        'photo': 'image/fuji-desktop.jpg',   # any picture inside static/image/
        'likes': 128,
        'comments': 14,
    },
]

# Adds "liked" and the like count to a post. Who liked what is kept in the session for now.
def with_like_state(request, post):
    liked = post['id'] in request.session.get('liked_posts', [])
    return {**post, 'liked': liked, 'like_count': post['likes'] + (1 if liked else 0)}

@never_cache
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
    posts = [with_like_state(request, p) for p in POSTS]
    return render(request, 'home.html', {'stories': stories, 'posts': posts})


@never_cache
@login_required(login_url="landing")
def reels(request):
    return render(request, 'reels.html')


@never_cache
@login_required(login_url="landing")
def messages(request):
    return render(request, 'messages.html')


@never_cache
@login_required(login_url="landing")
def search(request):
    students = User.objects.filter(
        is_active=True,
        is_staff=False
    ).exclude(pk=request.user.pk)

    relationships = FriendRequest.objects.filter(
        Q(sender=request.user) |
        Q(receiver=request.user)
    )

    friendship_status = {}

    now = timezone.now()
    cooldown = timedelta(seconds=60)

    for relationship in relationships:
        if relationship.sender_id == request.user.pk:
            other_id = relationship.receiver_id
            direction = "outgoing"
        else:
            other_id = relationship.sender_id
            direction = "incoming"

        friendship_status[other_id] = {
            "status": relationship.status,
            "direction": direction,
            "request_id": relationship.pk,
            "can_resend":(
                relationship.status == "rejected"
                and now - relationship.updated_at >= cooldown
            )
        }

    for student in students:
        student.friendship = friendship_status.get(student.pk)

    return render(request, "search.html", {
        "students": students
    })


@never_cache
@login_required(login_url="landing")
def notifications(request):
    return render(request, 'notifications.html')


@never_cache
@login_required(login_url="landing")
def create(request):
    return render(request, 'create.html')


@never_cache
@login_required(login_url="landing")
def more(request):
    return render(request, 'more.html')


@never_cache
@login_required(login_url="landing")
def profile(request):
    # What was saved before (empty the first time). Logging out erases it.
    saved = request.session.get('profile', {})

    if request.method == 'POST':  # the Save button was pressed
        form = ProfileForm(request.POST)
        if form.is_valid():
            dob = form.cleaned_data['date_of_birth']
            request.session['profile'] = {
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


@never_cache
@login_required(login_url="landing")
def like_post(request, post_id):
    post = next((p for p in POSTS if p['id'] == post_id), None)
    if post is None:
        raise Http404

    if request.method == 'POST':
        liked_posts = request.session.get('liked_posts', [])
        if post_id in liked_posts:
            liked_posts.remove(post_id)        # pressing again = unlike
        else:
            liked_posts.append(post_id)
        request.session['liked_posts'] = liked_posts   # assign it back so Django saves the change

        # HTMX asks for the button only; a normal form submit goes back to the page
        if request.headers.get('HX-Request'):
            return render(request, 'like_button.html', {'post': with_like_state(request, post)})

    return redirect('home')

@never_cache
@login_required(login_url="landing")
def search(request):
    students = User.objects.filter(
        is_active=True,
        is_staff=False
    ).exclude(pk=request.user.pk)

    query = request.GET.get("q", "").strip()

    if query:
        search_filter = (
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )

        if query.isdecimal() and len(query) <= 18:
            search_filter |= Q(pk=int(query))

        students = students.filter(search_filter)

    return render(request, "search.html", {
        "students": students,
        "query": query
    })