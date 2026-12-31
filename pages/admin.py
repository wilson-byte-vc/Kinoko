# Register your models here.

# pages/admin.py
from django.contrib import admin
from .models import Post    # the model from step 1


# @admin.register puts "Posts" in the admin sidebar (under a "Pages" heading),
# using the settings in the class below. Same idea as your StudentVerification admin.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    # The columns of the list page. short_text is the method further down.
    list_display = ("short_text", "author", "created_at")

    # A filter box on the right, by date (Today, Past 7 days...)
    list_filter = ("created_at",)

    # The search box looks in the caption and in the author's username (the email).
    # "author__username" follows the link from the post to its User.
    search_fields = ("text", "author__username")

    # A list column that shows only the first 60 characters, so the table stays tidy
    @admin.display(description="Post")
    def short_text(self, obj):
        return obj.text[:60]