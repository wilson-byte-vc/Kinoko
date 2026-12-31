from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from kinoko.models import FriendRequest, BlockedUser
from django.db.models import Q, Count      # Count: counts related rows (the likes) in one query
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
from .models import Post, Like, SavedPost             # replaces "from .models import Post"       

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
# Marks each post with "liked": did THIS student like it?
# One query fetches all of their likes, so the page doesn't ask once per post.
def with_like_state(user, posts):
    posts = list(posts)                                  # run the query now, so the attributes we set stay
    liked_ids = set(Like.objects.filter(user=user).values_list("post_id", flat=True))
    for post in posts:
        post.liked = post.id in liked_ids                # True or False for the heart
    return posts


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
    # annotate(like_count=Count("likes")) adds a like_count number to every post,
    # counted by the database in the same query. liked comes from with_like_state.
    posts = with_like_state(request.user, Post.objects.select_related('author__profile').annotate(like_count=Count('likes')))
    posts = with_saved_state(request.user, posts)     # adds post.saved for the bookmark button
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
        # get_or_create: finds this student's like, or makes it.
        # created is True when it didn't exist yet.
        like, created = Like.objects.get_or_create(user=request.user, post=post)
        if not created:
            like.delete()                        # it already existed, so pressing again = unlike

        # HTMX asks for the button only; a normal form submit goes back to the page
        if request.headers.get('HX-Request'):
            # fetch the post again with its fresh like count
            post = Post.objects.annotate(like_count=Count('likes')).get(id=post_id)
            post = with_like_state(request.user, [post])[0]
            return render(request, 'like_button.html', {'post': post})

    return redirect('home')



@never_cache
@login_required(login_url="landing")
def save_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)    # a real post, or a 404 page

    if request.method == 'POST':
        # get_or_create: finds this student's save, or makes it
        saved, created = SavedPost.objects.get_or_create(user=request.user, post=post)
        if not created:
            saved.delete()                        # it already existed, so pressing again = unsave

        # HTMX asks for the button only; a normal form submit goes back to the page
        if request.headers.get('HX-Request'):
            post = with_saved_state(request.user, [post])[0]
            return render(request, 'save_button.html', {'post': post})

    return redirect('home')



# Marks each post with "saved": did THIS student bookmark it?
# One query fetches all their saves, so the page doesn't ask once per post.
def with_saved_state(user, posts):
    posts = list(posts)
    saved_ids = set(SavedPost.objects.filter(user=user).values_list("post_id", flat=True))
    for post in posts:
        post.saved = post.id in saved_ids
    return posts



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

    # This student's likes, newest first (the Like model's Meta ordering does the sorting).
    # select_related fetches each post, its author and the profile in the same query.
    likes = Like.objects.filter(user=request.user).select_related("post__author__profile")

    # The page wants the posts, so take the post out of each like
    posts = [like.post for like in likes]

    return render(request, "activity.html", {"tab": tab, "posts": posts})



@never_cache
@login_required(login_url="landing")
def saved(request):
    # This student's saves, newest first, with each post, author and profile fetched in one query
    saves = SavedPost.objects.filter(user=request.user).select_related("post__author__profile")
    posts = [save.post for save in saves]         # the page wants the posts

    return render(request, "saved.html", {"posts": posts})