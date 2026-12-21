from django import forms
from django.utils import timezone

from django import forms
from .models import StudentVerification

# The list of boxes on the profile form. Django builds the HTML from this.
class ProfileForm(forms.Form):
    display_name = forms.CharField(max_length=50, required=False)
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    bio = forms.CharField(max_length=500, required=False, widget=forms.Textarea)

    # Extra check: a birthday can't be after today.
    def clean_date_of_birth(self):
        dob = self.cleaned_data['date_of_birth']
        if dob and dob > timezone.localdate():
            raise forms.ValidationError("Date of birth can't be in the future.")
        return dob
# hihi

# A ModelForm builds a form from a model and checks the input for us.
# Here it checks the two things a student gives us: the ID number and the card photo.
class StudentIDForm(forms.ModelForm):
    class Meta:
        model = StudentVerification
        fields = ["student_id", "id_photo"]       # only these two boxes; the rest is filled in by us