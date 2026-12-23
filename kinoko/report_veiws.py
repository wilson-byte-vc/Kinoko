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



# Only logged-in students can report; anyone else is sent to the landing page.
@never_cache
@login_required(login_url="landing")
def report_problem(request):
    if request.method == "POST":
        # request.POST holds what the student typed in the form
        form = ProblemReportForm(request.POST)

        if form.is_valid():
            # commit=False builds the report but does not save yet, so we can add the sender first
            report = form.save(commit=False)
            report.user = request.user        # who sent it
            report.save()                     # status starts as "open"

            # Redirect after a successful POST (so pressing refresh does not send it twice).
            # "?sent=1" tells the page to show the thank-you message.
            return redirect(reverse("report") + "?sent=1")
    else:
        form = ProblemReportForm()            # an empty form for a normal visit

    return render(request, "report.html", {
        "form": form,                                  # on a failed POST this holds the errors
        "sent": request.GET.get("sent") == "1",        # True only right after sending
    })