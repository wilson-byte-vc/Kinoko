from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import BlockedUser, FriendRequest

User = get_user_model()

@login_required
@require_POST
def block_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)

    if user == request.user:
        return redirect("search")

    BlockedUser.objects.get_or_create(
        blocker=request.user,
        blocked=user,
    )

    FriendRequest.objects.filter(
        Q(sender=request.user, receiver=user) |
        Q(sender=user, receiver=request.user)
    ).delete()

    return redirect("search")

@login_required
@require_POST
def unblock_user(request, user_id):
    BlockedUser.objects.filter(
        blocker=request.user,
        blocked_id=user_id,
    ).delete()

    return redirect("blocked_users")

@login_required
def blocked_users(request):
    blocks = BlockedUser.objects.filter(
        blocker=request.user
    ).select_related("blocked").order_by("-created_at")

    return render(request, "blocked_users.html",{
        "blocks": blocks
    })