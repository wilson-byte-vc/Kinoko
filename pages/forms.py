from django import forms
from django.utils import timezone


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