
from django.core.exceptions import ValidationError

from allauth.socialaccount.models import SocialAccount

from apps.emails.models import Email
from apps.files.models import File
from apps.files.validators import validate_uploaded_files


def get_connected_email(user):
    """
    Get the email address of the connected Google account.
    """

    social_account = SocialAccount.objects.filter(
        user=user,
        provider="google",
    ).first()

    if not social_account:
        return ""

    return social_account.extra_data.get("email", "")


def get_email_context(
    profile,
    connected_email,
    form=None,
    selected_email=None,
    request=None,
    **extra_context,
):
    """
    Build common context for the Email Activity page.
    """

    from apps.emails.forms import EmailActivityForm

    if form is None:
        form = EmailActivityForm()

    drafts = Email.objects.filter(
        profile=profile,
        status="draft",
    ).order_by("-updated_at")

    failed_emails = Email.objects.filter(
        profile=profile,
        status="failed",
    ).order_by("-updated_at")

    sent_emails = Email.objects.filter(
        profile=profile,
        status="sent",
    ).order_by("-sent_at")[:20]

    recipient_data = None

    if request and request.method == "POST":
        recipient_data = {
            "to": request.POST.getlist("to"),
            "cc": request.POST.getlist("cc"),
            "bcc": request.POST.getlist("bcc"),
        }

    elif selected_email:
        recipient_data = {
            "to": selected_email.to,
            "cc": selected_email.cc,
            "bcc": selected_email.bcc,
        }

    context = {
        "form": form,
        "connected_email": connected_email,
        "draft": (
            selected_email
            if selected_email and selected_email.status == "draft"
            else None
        ),
        "failed_email": (
            selected_email
            if selected_email and selected_email.status == "failed"
            else None
        ),
        "selected_email": selected_email,
        "drafts": drafts,
        "failed_emails": failed_emails,
        "sent_emails": sent_emails,
        "existing_attachments": (
            get_email_attachments(selected_email, profile)
            if selected_email
            else []
        ),
        "recipient_data": recipient_data,
    }

    context.update(extra_context)

    return context


def get_selected_email(profile, email_id):
    """
    Restore a draft or failed email during a POST request.
    """

    if not email_id:
        return None

    return Email.objects.filter(
        id=email_id,
        profile=profile,
        status__in=["draft", "failed"],
    ).first()


def get_email_attachments(email_record, profile):
    """
    Get saved attachments belonging to an email.
    """

    return email_record.attachments.filter(
        profile=profile,
        source="email",
    )


def validate_email_attachments(existing_attachments, uploaded_files):
    """
    Validate existing and newly uploaded email attachments together.
    """

    uploaded_files = validate_uploaded_files(uploaded_files)

    total_files = len(existing_attachments) + len(uploaded_files)

    if total_files > File.MAX_FILES:
        raise ValidationError(
            "You can have a maximum of 5 email attachments."
        )

    total_size = sum(
        attachment.file_size
        for attachment in existing_attachments
    ) + sum(
        uploaded_file.size
        for uploaded_file in uploaded_files
    )

    if total_size > File.MAX_TOTAL_SIZE:
        raise ValidationError(
            "The total email attachment size cannot exceed 10 MB."
        )

    return uploaded_files


def remove_email_attachments(email_record, profile, attachment_ids):
    """
    Remove selected attachments from an email.
    """

    if not attachment_ids:
        return

    attachments = email_record.attachments.filter(
        id__in=attachment_ids,
        profile=profile,
        source="email",
    )

    delete_email_attachments(attachments)


def delete_email_attachments(attachments):
    """
    Delete attachment records and their stored files.
    """

    for attachment in attachments:
        if attachment.file:
            attachment.file.delete(save=False)

        attachment.delete()


def delete_email_record(email_record, profile):
    """
    Delete an email and all its attachments.
    """

    if email_record.profile != profile:
        return

    attachments = get_email_attachments(email_record, profile)

    delete_email_attachments(attachments)

    email_record.delete()


def save_email_attachments(email_record, profile, uploaded_files):
    """
    Save newly uploaded email attachments.
    """

    for uploaded_file in uploaded_files:
        File.objects.create(
            profile=profile,
            email=email_record,
            source="email",
            file=uploaded_file,
            original_name=uploaded_file.name,
            file_type=uploaded_file.content_type or "",
            file_size=uploaded_file.size,
        )
