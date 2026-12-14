from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import Http404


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