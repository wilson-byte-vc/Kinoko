from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from kinoko.models import FriendRequest, BlockedUser
from django.db.models import Q
from django.views.decorators.cache import never_cache
from django.utils import timezone
from datetime import timedelta
from django.http import Http404
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from .post_forms import PostForm      # the form from Part A

# get_object_or_404: fetch one row, or show a "404 Not Found" page if it doesn't exist
from django.shortcuts import render, redirect, get_object_or_404

from kinoko.models import FriendRequest, BlockedUser
from .models import Post          # the model from step 1 (the dot means "this same app")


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

# Sample communities. Later these come from the database.
# Sample communities. Later these come from the database.
COMMUNITIES = [
    {'name': 'Badminton Club', 'latest': 'Mika: Court is free at 5pm', 'unread': 4},
    {'name': 'eSports Club', 'latest': 'Arif: Who is joining tonight?', 'unread': 11},
    {'name': 'Photography Club', 'latest': 'Sofia: Uploaded the lake photos', 'unread': 0},
    {'name': 'Hiking Society', 'latest': 'Daniel: Meet at the main gate', 'unread': 38},
    {'name': 'Coding Club', 'latest': '', 'unread': 0},
]




# Adds "liked" and "like_count" to a Post so like_button.html can use them.
# Who liked what is still kept in the session for now.
def with_like_state(request, post):
    post.liked = post.id in request.session.get('liked_posts', [])   # did this person like it?
    post.like_count = 1 if post.liked else 0   # TODO step 5: count real likes from a Like table
    return post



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
    # select_related loads each post's author and profile in the same query,
    # so the page doesn't ask the database again for every post.
    # The model's Meta already sorts the newest post first.
    posts = [with_like_state(request, p) for p in Post.objects.select_related('author__profile')]
    return render(request, 'home.html', {'stories': stories, 'posts': posts, 'communities': COMMUNITIES})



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

    blocked_relationships = BlockedUser.objects.filter(
        Q (blocker=request.user) | Q(blocked=request.user)
    )

    blocked_ids = set()

    for block in blocked_relationships:
        if block.blocker_id == request.user.pk:
            blocked_ids.add(block.blocked_id)
        else:
            blocked_ids.add(block.blocker_id)

    students = students.exclude(pk__in=blocked_ids)

    # Search by name or account ID
    query = request.GET.get("q", "").strip()

    if query:
        search_filter = (
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )

        if query.isdecimal() and len(query) <= 18:
            search_filter |= Q(pk=int(query))

        students = students.filter(search_filter)

    # Retrieve friendship relationships
    relationships = FriendRequest.objects.filter(
        Q(sender=request.user) |
        Q(receiver=request.user)
    )

    friendship_status = {}

    now = timezone.now()
    cooldown = timedelta(minutes=10)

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
            "can_resend": (
                relationship.status == "rejected"
                and now - relationship.updated_at >= cooldown
            )
        }

    for student in students:
        student.friendship = friendship_status.get(student.pk)

    return render(request, "search.html", {
        "students": students,
        "query": query
    })



@never_cache
@login_required(login_url="landing")
def notifications(request):
    return render(request, 'notifications.html')



@never_cache
@login_required(login_url="landing")
def create(request):
    if request.method == "POST":
        # request.POST holds the caption, request.FILES holds the uploaded photo
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)   # build the Post, but don't save yet
            post.author = request.user       # the logged-in student, never taken from the form
            post.save()                      # now write it to the database
            return redirect("home")          # redirect after posting, so Refresh can't post twice
    else:
        form = PostForm()                    # first visit: an empty form
    return render(request, "create.html", {"form": form})



@never_cache                                  # the browser must not reuse an old copy of this page
@login_required(login_url="landing")          # logged-out visitors are sent to the landing page
def settings(request):
    # Which section is open?
    #   /settings/                    -> "account"
    #   /settings/?section=appearance -> "appearance"
    # request.GET holds whatever comes after the "?" in the address.
    # .get("section") gives None when it is missing, so a plain /settings/ falls to "account".
    # Anything other than "appearance" (a typo, junk typed into the address) also falls to
    # "account", so the template only ever receives one of the two known values.
    section = "appearance" if request.GET.get("section") == "appearance" else "account"

    # The dictionary is the "context": its keys become variable names in the template,
    # so settings.html will be able to write {% if section == "appearance" %}.
    return render(request, "settings.html", {"section": section})


@never_cache
@login_required(login_url="landing")
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)   # a real post, or a 404 page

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

# For the theme changing
@require_POST
def set_theme(request):
    theme = request.POST.get("theme")
    if theme in ("light", "dark"):
        request.session["theme"] = theme

    # go back to the page the person was on, but only if it is on this site
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect("home")
    return redirect(next_url)

@never_cache
@login_required(login_url="landing")
def activity(request):
    # which tab: /activity/ is Likes, /activity/?tab=comments is Comments
    tab = "comments" if request.GET.get("tab") == "comments" else "likes"

    posts_by_id = {p["id"]: p for p in POSTS}
    liked_ids = request.session.get("liked_posts", [])
    # reversed, so the newest like comes first
    posts = [posts_by_id[i] for i in reversed(liked_ids) if i in posts_by_id]

    return render(request, "activity.html", {"tab": tab, "posts": posts})

@never_cache
@login_required(login_url="landing")
def saved(request):
    posts_by_id = {p["id"]: p for p in POSTS}
    saved_ids = request.session.get("saved_posts", [])
    # reversed, so the newest save comes first
    posts = [posts_by_id[i] for i in reversed(saved_ids) if i in posts_by_id]

    return render(request, "saved.html", {"posts": posts})