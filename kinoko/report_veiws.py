from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache

from .models import ProblemReport


# A ModelForm builds the form from the ProblemReport model.
# The student only fills in two things: the category and the message.
class ProblemReportForm(forms.ModelForm):
    class Meta:
        model = ProblemReport
        fields = ["category", "message"]
        labels = {
            "category": "What is it about?",
            "message": "What went wrong?",
        }
        widgets = {
            "message": forms.Textarea(attrs={
                "rows": 6,
                "placeholder": "Tell us what you did and what happened.",
            }),
        }

    # Replace Django's default "---------" first option with friendlier words.
    # The empty value "" means "nothing chosen yet", so the form still asks the student to choose.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "Choose one")] + list(ProblemReport.Category.choices)

   # Django runs clean_<fieldname>() after its own checks on that field.
    # Raising ValidationError means "reject this and show this message".
    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 50:
            raise forms.ValidationError("Please give us a little more detail (at least 50 characters).")
        return message

