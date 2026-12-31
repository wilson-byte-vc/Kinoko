"""
URL configuration for kinoko project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.views.decorators.cache import never_cache
from pages import views, profile_views
from kinoko import account_views, report_views
from django.urls import path
from django.conf import settings                    # lets us read DEBUG and the media settings
from django.conf.urls.static import static          # a helper that serves uploaded files
from . import block_views, delete_account_views

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', views.index, name='landing'),
    path('home/', views.home, name='home'),
    path('reels/', views.reels, name='reels'),
    path('messages/', views.messages, name='messages'),
    path('search/', views.search, name='search'),
    path('notifications/', views.notifications, name='notifications'),
    path('create/', views.create, name='create'),
    path('activity/', views.activity, name='activity'),
    path('saved/', views.saved, name='saved'),

    path('settings/', views.settings, name='settings'),
    path('theme/', views.set_theme, name='set_theme'),
    path('report/', report_views.report_problem, name='report'),

    path('profile/', profile_views.profile, name='profile'),
    path('profile/edit/', profile_views.profile_edit, name='profile_edit'),
    path('profile/setup/', profile_views.profile_setup, name='profile_setup'),
    path('profile/check-username/', profile_views.username_status, name='check_username'),
    path('posts/<int:post_id>/like/', views.like_post, name='like_post'),
    path('posts/<int:post_id>/save/', views.save_post, name='save_post'),

    path('register/', account_views.register, name='register'),
    path('check-password/', account_views.check_password, name='check_password'),
    path('check-password-match/', account_views.check_password_match, name='check_password_match'),
    path('toggle-password/', account_views.toggle_password, name='toggle_password'),
    path('verify/<uid>/<token>/', account_views.verify_email, name='verify_email'),
    path('resend-verification/', account_views.resend_verification, name='resend_verification'),

    path('login/', account_views.login_view, name ='login'),

    path('logout/', account_views.logout_view, name='logout'),
    path('check-session/', account_views.check_session, name='check_session'),

    path('password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='password_reset.html',
            email_template_name='password_reset_email.html',
            subject_template_name='password_reset_subject.txt'
        ),
        name='password_reset'),

    path('password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='password_reset_done.html'
        )
        ,name='password_reset_done'),

    path('password-reset/<uidb64>/<token>/',
        account_views.CustomPasswordResetConfirmView.as_view(
            template_name='password_reset_confirm.html'
        ),
        name='password_reset_confirm'),

    path('password-reset/complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='password_reset_complete.html'
        ),
        name='password_reset_complete'),

    path('change-password/',
         never_cache(
            auth_views.PasswordChangeView.as_view(
                template_name='password_change.html'
            )
        ),
        name='password_change'),

   path('change-password/done/',
        never_cache(
            auth_views.PasswordChangeDoneView.as_view(
                template_name='password_change_done.html'
            )
        ),
        name='password_change_done'),

    path(
        "friend-request/send/<int:user_id>",
        account_views.send_friend_request,
        name="send_friend_request"
    ),

    path(
        "friend-request/accept/<int:request_id>/",
        account_views.accept_friend_request,
        name="accept_friend_request"
    ),

    path(
        "friend-request/reject/<int:request_id>/",
        account_views.reject_friend_request,
        name="reject_friend_request"
    ),

    path(
        "friend-request/cancel/<int:request_id>/",
        account_views.cancel_friend_request,
        name="cancel_friend_request"
    ),

    path(
        "friend-request/remove/<int:request_id>/",
        account_views.remove_friend,
        name="remove_friend"
    ),

    path(
        "friend-requests/",
        account_views.friend_request,
        name="friend_requests"
    ),

    path(
        "friends/",
        account_views.friends_list,
        name="friends_list"
    ),

    path(
        "block/<int:user_id>/",
        block_views.block_user,
        name="block_user"
    ),

    path(
        "unblock/<int:user_id>/",
        block_views.unblock_user,
        name="unblock_user"
    ),

    path(
        "blocked-users/",
        block_views.blocked_users,
        name="blocked_users"
    ),

    path(
        "delete-account/",
        delete_account_views.delete_account,
        name="delete_account"
    ),
]

# While DEBUG is on (on your own computer), the dev server hands out the uploaded photos.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)