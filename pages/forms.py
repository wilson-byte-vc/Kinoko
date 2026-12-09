import base64
from io import BytesIO

from django import forms
from django.utils import timezone
from PIL import Image, ImageOps

MAX_PICTURE_MB = 5
PICTURE_SIZE = 256  # pictures are cropped to a square this many pixels wide


# The list of boxes on the profile form. Django builds the HTML from this.
class ProfileForm(forms.Form):
    display_name = forms.CharField(max_length=50, required=False)
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    bio = forms.CharField(max_length=500, required=False, widget=forms.Textarea)
    picture = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'accept': 'image/*'}),
    )
    remove_picture = forms.BooleanField(required=False)

    # Check the picture, then shrink it and turn it into text so the session can hold it.
    def clean_picture(self):
        upload = self.cleaned_data['picture']
        if not upload:
            return ''
        if upload.size > MAX_PICTURE_MB * 1024 * 1024:
            raise forms.ValidationError(f"Picture must be smaller than {MAX_PICTURE_MB} MB.")

        try:
            upload.seek(0)
            image = ImageOps.exif_transpose(Image.open(upload))  # keeps phone photos upright
            image = ImageOps.fit(image.convert('RGB'), (PICTURE_SIZE, PICTURE_SIZE))
            result = BytesIO()
            image.save(result, format='JPEG', quality=85)
        except OSError:
            raise forms.ValidationError("That picture couldn't be opened. Try another one.")

        return 'data:image/jpeg;base64,' + base64.b64encode(result.getvalue()).decode()

    # Extra check: a birthday can't be after today.
    def clean_date_of_birth(self):
        dob = self.cleaned_data['date_of_birth']
        if dob and dob > timezone.localdate():
            raise forms.ValidationError("Date of birth can't be in the future.")
        return dob
