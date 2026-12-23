from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html

from .models import StudentVerification

from .models import ProblemReport, StudentVerification

# The big title in the bar at the top of every admin page, including the login page
admin.site.site_header = "Kinoko Admin"
# The words shown after the page name in the browser tab
admin.site.site_title = "Kinoko Admin"
# The heading on the admin home page, after logging in
admin.site.index_title = "Manage Kinoko"
# Register your models here.


# This code customizes how the StudentVerification model appears and behaves inside Django's built-in admin panel (/admin/).
# It gives staff members a dashboard to view, search, filter, and approve or reject student verification requests.
# @admin.register puts this model on the /admin/ site, using the settings in the class below
@admin.register(StudentVerification)
class StudentVerificationAdmin(admin.ModelAdmin):
    # The columns of the list page
    list_display = ("student_id", "user", "status", "submitted_at", "reviewed_by")

    # A filter box on the right: All / Pending / Approved / Rejected
    list_filter = ("status",)

    # The search box looks in the student ID and in the account's email (the username is the email)
    search_fields = ("student_id", "user__username")

    # Oldest application first, so nobody waits at the bottom of the list
    ordering = ("submitted_at",)

    # The two choices in the "Action" drop-down above the list (the methods below)
    actions = ["approve_selected", "reject_selected"]

    # Shown on the page of one application, but the admin cannot type in them
    readonly_fields = ("photo_preview", "submitted_at", "reviewed_at", "reviewed_by")

    # The order of the boxes on the page of one application
    fields = (
        "user", "student_id", "id_photo", "photo_preview",
        "status", "submitted_at", "reviewed_at", "reviewed_by",
    )


    # displays a clickable thumbnail of the student's uploaded ID photo inside the Django admin page,
    # allowing an admin to view the image directly instead of just seeing a plain file link,
    # and click it to open the full-size image in a new tab (or showing "No photo" if nothing was uploaded).
    # Shows the ID photo as a picture; clicking it opens the full size in a new tab
    @admin.display(description="ID photo (click to enlarge)")
    def photo_preview(self, obj):
        if not obj.id_photo:
            return "No photo"
        # format_html is the safe way to put a value inside HTML
        return format_html(
            '<a href="{0}" target="_blank"><img src="{0}" style="max-width: 320px;"></a>',
            obj.id_photo.url,
        )

    # a bulk admin action that approves all checked student verification requests in a single database query, automatically recording
    # the approval timestamp and the admin user who reviewed them, then displaying a confirmation banner with the total count.
    # Runs when the admin picks "Approve selected students" in the Action drop-down.
    # queryset = the rows that were ticked. .update() changes them all in one go.
    @admin.action(description="Approve selected students")
    def approve_selected(self, request, queryset):
        count = queryset.update(
            status=StudentVerification.Status.APPROVED,
            reviewed_at=timezone.now(),      # when
            reviewed_by=request.user,        # who: the admin who is logged in
        )
        self.message_user(request, f"{count} student(s) approved.")

    #  the companion bulk admin action that rejects all checked student verification requests in one database query,
    #  logging the rejection timestamp and the reviewing admin, then showing a confirmation banner.
    @admin.action(description="Reject selected students")
    def reject_selected(self, request, queryset):
        count = queryset.update(
            status=StudentVerification.Status.REJECTED,
            reviewed_at=timezone.now(),
            reviewed_by=request.user,
        )
        self.message_user(request, f"{count} student(s) rejected.")


    # automatically records the reviewing admin and current timestamp 
    # whenever an admin manually changes the status field on an individual student's detail page and clicks Save.
    # Runs every time an admin saves the page of one application.
    # If they changed the status there, record who did it and when.
    def save_model(self, request, obj, form, change):
        if "status" in form.changed_data:
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)



# The admin screen for reports: /admin/ > Problem reports
@admin.register(ProblemReport)
class ProblemReportAdmin(admin.ModelAdmin):
    list_display = ("category", "short_message", "user", "status", "created_at")
    list_filter = ("status", "category")
    search_fields = ("message", "user__username")

    # Open reports first, then newest first ("-" means biggest first)
    ordering = ("status", "-created_at")

    actions = ["mark_resolved"]

    # What the student wrote cannot be edited by the admin; only the status can change
    readonly_fields = ("user", "category", "message", "created_at", "resolved_at", "resolved_by")

    # Admins only review reports. They don't create them, so hide the Add button.
    def has_add_permission(self, request):
        return False

    # A list column: only the first 60 characters of the message, so the table stays tidy
    @admin.display(description="Message")
    def short_message(self, obj):
        return obj.message[:60]

    # Runs when the admin picks "Mark selected reports as resolved" in the Action drop-down
    @admin.action(description="Mark selected reports as resolved")
    def mark_resolved(self, request, queryset):
        count = queryset.update(
            status=ProblemReport.Status.RESOLVED,
            resolved_at=timezone.now(),
            resolved_by=request.user,
        )
        self.message_user(request, f"{count} report(s) marked as resolved.")

    # Runs when an admin saves one report. Keeps "resolved by / at" in step with the status.
    def save_model(self, request, obj, form, change):
        if "status" in form.changed_data:
            if obj.status == ProblemReport.Status.RESOLVED:
                obj.resolved_at = timezone.now()
                obj.resolved_by = request.user
            else:
                # Re-opened: clear the "resolved" details
                obj.resolved_at = None
                obj.resolved_by = None
        super().save_model(request, obj, form, change)