import base64
import re
from datetime import date
from io import BytesIO

from django import forms
from django.core.files.base import ContentFile
from django.urls import reverse_lazy
from PIL import Image, ImageOps

from .models import Profile

LATEST_BIRTH_DATE = date(2009, 12, 31)  # students must be born on or before this day
MAX_PICTURE_MB = 5
MAX_ID_PHOTO_MB = 10
PICTURE_SIZE = 256    # profile pictures are cropped to a square this many pixels wide
ID_PHOTO_SIDE = 1280  # the ID photo is shrunk so its longest side is at most this many pixels

USERNAME_PATTERN = re.compile(r'^[a-z0-9_.]{3,30}$')
USERNAME_RULE = "Use 3 to 30 letters, numbers, dots or underscores."


# ---------- helpers ----------

# Opens an uploaded picture, turns it upright, and makes it a plain RGB image.
def open_image(upload, max_mb):
    if upload.size > max_mb * 1024 * 1024:
        raise forms.ValidationError(f"Picture must be smaller than {max_mb} MB.")
    try:
        upload.seek(0)
        image = ImageOps.exif_transpose(Image.open(upload))  # keeps phone photos upright
        return image.convert('RGB')
    except (OSError, Image.DecompressionBombError):
        raise forms.ValidationError("That picture couldn't be opened. Try another one.")


def to_jpeg_bytes(image):
    result = BytesIO()
    image.save(result, format='JPEG', quality=85)
    return result.getvalue()


# Checks a username and returns it in lowercase. Used by the forms and by the live check.
# `own_profile` lets people keep their own current name when editing.
def check_username(value, own_profile=None):
    value = value.strip().lower()
    if not USERNAME_PATTERN.match(value):
        raise forms.ValidationError(USERNAME_RULE)
    taken = Profile.objects.filter(username=value)
    if own_profile is not None:
        taken = taken.exclude(pk=own_profile.pk)
    if taken.exists():
        raise forms.ValidationError("That username is already taken.")
    return value


# The username box. When you type in it, HTMX asks the server if the name is free
# and shows the answer in the element with id="username-status".
def username_field():
    return forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'autocomplete': 'off',
            'hx-get': reverse_lazy('check_username'),
            'hx-trigger': 'keyup changed delay:400ms',
            'hx-target': '#username-status',
            'hx-swap': 'innerHTML',
        }),
    )


# ---------- first-time setup ----------

class ProfileSetupForm(forms.Form):
    username = username_field()
    # "max" greys out later dates in the calendar. The real check is clean_date_of_birth below.
    date_of_birth = forms.DateField(widget=forms.DateInput(
        attrs={'type': 'date', 'max': LATEST_BIRTH_DATE.isoformat()}, format='%Y-%m-%d'))
    gender = forms.ChoiceField(choices=[('', 'Choose one')] + Profile.GENDER_CHOICES)
    # The camera script on the setup page fills this hidden box with the photo, written as text.
    # It is not a file box, so an uploaded file is never accepted.
    student_id = forms.CharField(
        widget=forms.HiddenInput,
        error_messages={'required': "Take a photo of your student ID."},
    )

    def clean_username(self):
        return check_username(self.cleaned_data['username'])

    # Nobody born after 2009 can finish the setup.
    def clean_date_of_birth(self):
        dob = self.cleaned_data['date_of_birth']
        if dob > LATEST_BIRTH_DATE:
            raise forms.ValidationError("Date of birth must be in 2009 or earlier.")
        return dob

    # Turn the camera's text back into a picture, shrink it and keep it as JPEG bytes.
    def clean_student_id(self):
        start = 'data:image/jpeg;base64,'  # how the camera script's text always begins
        text = self.cleaned_data['student_id']
        try:
            if not text.startswith(start):
                raise ValueError
            photo = ContentFile(base64.b64decode(text[len(start):], validate=True))
        except ValueError:
            raise forms.ValidationError("That photo didn't come through. Take it again.")
        image = open_image(photo, MAX_ID_PHOTO_MB)
        image.thumbnail((ID_PHOTO_SIDE, ID_PHOTO_SIDE))  # shrinks only, keeps the shape
        return to_jpeg_bytes(image)


# ---------- editing the profile later ----------
# Only the things that may change are in this list. Date of birth, gender and email are
# not here, so even a faked request can't change them.

class ProfileEditForm(forms.Form):
    username = username_field()
    bio = forms.CharField(max_length=500, required=False, widget=forms.Textarea(attrs={'rows': 4}))
    picture = forms.ImageField(required=False, widget=forms.FileInput(attrs={'accept': 'image/*'}))
    remove_picture = forms.BooleanField(required=False)

    def __init__(self, *args, profile, **kwargs):
        self.profile = profile
        super().__init__(*args, **kwargs)
        if not self.is_bound:  # opening the form: fill it with what is saved
            self.initial = {'username': profile.username, 'bio': profile.bio}

    def clean_username(self):
        return check_username(self.cleaned_data['username'], own_profile=self.profile)

    # Shrink the new picture to a small square and turn it into text.
    def clean_picture(self):
        upload = self.cleaned_data['picture']
        if not upload:
            return ''
        image = ImageOps.fit(open_image(upload, MAX_PICTURE_MB), (PICTURE_SIZE, PICTURE_SIZE))
        return 'data:image/jpeg;base64,' + base64.b64encode(to_jpeg_bytes(image)).decode()
