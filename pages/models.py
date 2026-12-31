from django.conf import settings
from django.db import models

# One row per student: what they filled in on the first-time setup page.
# Saved in the database, so it stays after logging out (the old session version didn't).
class Profile(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not', 'Prefer not to say'),
    ]

    # Links this profile to the login account (the email + password from registering).
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')

    username = models.CharField(max_length=30, unique=True)  # can be edited
    date_of_birth = models.DateField()                       # fixed after setup
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)  # fixed after setup

    bio = models.CharField(max_length=500, blank=True)       # can be edited
    picture = models.TextField(blank=True)                   # small JPEG kept as text, can be changed

    # Photo of the student ID. Raw JPEG bytes. No page shows it or links to it.
    student_id_photo = models.BinaryField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username



# pages/models.py  (add at the bottom, under Profile)

# One row per post a student writes on the home feed.
class Post(models.Model):
    # Who wrote it. ForeignKey = "many posts belong to one user".
    # CASCADE: if the account is deleted, their posts go with it.
    # related_name="posts" lets us write user.posts.all() later.
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")

    # The caption. CharField = short text with a limit (500 characters).
    text = models.CharField(max_length=500)

    # An optional picture. blank=True means the form may leave it empty.
    # upload_to="posts/" saves it in media/posts/ (your MEDIA settings already exist).
    photo = models.ImageField(upload_to="posts/", blank=True)

    # Filled in automatically with the time the post is created.
    created_at = models.DateTimeField(auto_now_add=True)

    # Meta holds settings about the table itself.
    class Meta:
        # "-" means biggest first, so the newest post is first everywhere.
        ordering = ["-created_at"]

    # How a post is written as text, e.g. in the admin.
    def __str__(self):
        return f"{self.author.username}: {self.text[:30]}"
    
# pages/models.py  (add at the bottom, under Post)



# One row = one student liked one post.
class Like(models.Model):
    # Who pressed the heart. If the account is deleted, their likes go too.
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes")

    # Which post. If the post is deleted, its likes go too.
    # related_name="likes" lets us write post.likes.count() and Count("likes") later.
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")

    # When it happened (filled in automatically). The Activity page will sort by it.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # The database itself refuses a second row with the same user and post,
        # so nobody can like the same post twice, even by double-clicking fast.
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="one_like_per_user_per_post"),
        ]
        ordering = ["-created_at"]      # newest like first

    def __str__(self):
        return f"{self.user.username} likes post {self.post_id}"



# One row = one student saved one post (the bookmark button).
class SavedPost(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_posts")

    # related_name="saves" lets us write post.saves.count() if we ever want it
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="saves")

    created_at = models.DateTimeField(auto_now_add=True)    # when it was saved

    class Meta:
        # The database refuses a second row with the same user and post
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="one_save_per_user_per_post"),
        ]
        ordering = ["-created_at"]      # newest save first

    def __str__(self):
        return f"{self.user.username} saved post {self.post_id}"

