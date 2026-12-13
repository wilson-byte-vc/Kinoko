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
from pages import views
from kinoko import account_views
from django.urls import path

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', views.index, name='landing'),
    path('home/', views.home, name='home'),
    path('reels/', views.reels, name='reels'),
    path('messages/', views.messages, name='messages'),
    path('search/', views.search, name='search'),
    path('notifications/', views.notifications, name='notifications'),
    path('create/', views.create, name='create'),
    path('more/', views.more, name='more'), 

    path('profile/', views.profile, name='profile'),
    path('posts/<int:post_id>/like/', views.like_post, name='like_post'),

    path('register/', account_views.register, name='register'),
    path('check-password/', account_views.check_password, name='check_password'),
    path('verify/<uid>/<token>/', account_views.verify_email, name='verify_email'),
    path('resend-verification/', account_views.resend_verification, name='resend_verification'),
    path('login/', account_views.login_view, name ='login'),
    path('logout/', account_views.logout_view, name='logout'),

   
]
