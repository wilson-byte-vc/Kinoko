# pages/post_forms.py  (new file)
from django import forms
from .models import Post

# The biggest photo we accept, in megabytes
MAX_PHOTO_MB = 5


# A ModelForm builds the form from the Post model, like your ProblemReportForm.
# The student fills in only the caption and the photo. The author is set in the view.
class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["text", "photo"]
        labels = {
            "text": "What do you want to share?",
            "photo": "Photo (optional)",
        }
        widgets = {
            "text": forms.Textarea(attrs={"rows": 4, "placeholder": "Write something for your friends..."}),
            # accept="image/*" makes the file picker show pictures only (a hint; the server checks too)
            "photo": forms.FileInput(attrs={"accept": "image/*"}),
        }

    # Django runs clean_<fieldname>() after its own checks on that field.
    # Django already checks that the file is a real image (it uses Pillow); we add a size limit.
    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > MAX_PHOTO_MB * 1024 * 1024:
            raise forms.ValidationError(f"That photo is too big. Please choose one under {MAX_PHOTO_MB} MB.")
        return photo