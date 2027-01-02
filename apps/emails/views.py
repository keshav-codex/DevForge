from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.http import JsonResponse

from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)

from allauth.socialaccount.models import SocialAccount

import json

from apps.ai.services import generate_email_assistance

from apps.emails.forms import EmailActivityForm
from apps.emails.models import Email
from apps.emails.services import send_email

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

    return social_account.extra_data.get(
        "email",
        "",
    )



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
            selected_email.attachments.filter(
                profile=profile,
                source="email",
            )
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



def remove_email_attachments(email_record, profile, attachment_ids):
    attachments = email_record.attachments.filter(
        id__in=attachment_ids,
        profile=profile,
        source="email",
    )

    for attachment in attachments:
        attachment.file.delete(save=False)
        attachment.delete()


def delete_email_record(email_record, profile):
    attachments = email_record.attachments.filter(
        profile=profile,
        source="email",
    )

    for attachment in attachments:
        attachment.file.delete(save=False)
        attachment.delete()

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

def validate_email_attachment_total(existing_attachments, uploaded_files):
    """
    Validate the total number and size of email attachments.
    """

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

@login_required
def activity(request):
    """
    Email Activity page.
    """

    profile = request.user.profile

    connected_email = get_connected_email(
        request.user
    )

    # Delete draft or failed email.
    if (
        request.method == "POST"
        and request.POST.get("email_action") == "delete_email"
    ):

        email_record = get_object_or_404(
            Email,
            id=request.POST.get("email_id"),
            profile=profile,
            status__in=["draft", "failed"],
        )

        delete_email_record(email_record, profile)

        return redirect(request.path)

    # Restore selected email during POST.
    selected_email = None

    if request.method == "POST":

        selected_email = get_selected_email(
            profile,
            request.POST.get("email_id"),
        )

    # GET request.
    if request.method == "GET":

        draft_id = request.GET.get("draft")
        failed_id = request.GET.get("failed")

        if draft_id:

            selected_email = get_object_or_404(
                Email,
                id=draft_id,
                profile=profile,
                status="draft",
            )

        elif failed_id:

            selected_email = get_object_or_404(
                Email,
                id=failed_id,
                profile=profile,
                status="failed",
            )

        form = EmailActivityForm(
            initial={
                "subject": selected_email.subject,
                "body": selected_email.body,
            } if selected_email else None
        )

        extra_context = {}

        if request.GET.get("saved") == "1":

            extra_context["success"] = (
                "Draft saved successfully."
            )

        elif request.GET.get("sent") == "1":

            extra_context["success"] = (
                "Email sent successfully."
            )

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=selected_email,
                **extra_context,
            ),
        )

        # Automatically save email draft.
    if request.POST.get("email_action") == "auto_save":

        to = request.POST.getlist("to")
        cc = request.POST.getlist("cc")
        bcc = request.POST.getlist("bcc")

        subject = request.POST.get("subject", "").strip()
        body = request.POST.get("body", "").strip()

        # Do not create an empty draft.
        if not any([to, cc, bcc, subject, body]) and not (
            selected_email and selected_email.status == "draft"
        ):
            return JsonResponse({
                "saved": False,
            })

        # Update an existing draft.
        if selected_email and selected_email.status == "draft":

            email_record = selected_email

            email_record.to = to
            email_record.cc = cc
            email_record.bcc = bcc
            email_record.subject = subject
            email_record.body = body

            email_record.save()

        else:

            # Create a new draft.
            email_record = Email.objects.create(
                profile=profile,
                to=to,
                cc=cc,
                bcc=bcc,
                subject=subject,
                body=body,
                status="draft",
            )

        return JsonResponse({
            "saved": True,
            "email_id": email_record.id,
        })
    
    # Save email draft.
    if request.POST.get("email_action") == "save_draft":

        form = EmailActivityForm(
            request.POST,
            request.FILES,
        )

        if not form.is_valid():

            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=form,
                    selected_email=selected_email,
                    request=request,
                    error="Please check the email details.",
                ),
            )

        uploaded_files = request.FILES.getlist(
            "attachments"
        )

        try:

            uploaded_files = validate_uploaded_files(
                uploaded_files
            )

            existing_attachments = []

            if selected_email:

                existing_attachments = list(
                    selected_email.attachments.filter(
                        profile=profile,
                        source="email",
                    ).exclude(
                        id__in=request.POST.getlist("remove_attachments")
                    )
                )

            validate_email_attachment_total(
                existing_attachments,
                uploaded_files,
            )

        except ValidationError as error:

            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=form,
                    selected_email=selected_email,
                    request=request,
                    error=error.message,
                ),
            )

        draft_id = request.POST.get("email_id")

        if draft_id:

            email_record = get_object_or_404(
                Email,
                id=draft_id,
                profile=profile,
                status="draft",
            )

        else:

            email_record = Email(
                profile=profile,
            )

        email_record.to = form.cleaned_data["to"]
        email_record.cc = form.cleaned_data["cc"]
        email_record.bcc = form.cleaned_data["bcc"]

        email_record.subject = form.cleaned_data["subject"]
        email_record.body = form.cleaned_data["body"]

        email_record.status = "draft"
        email_record.save()

        remove_email_attachments(
            email_record,
            profile,
            request.POST.getlist("remove_attachments"),
        )

        save_email_attachments(
            email_record,
            profile,
            uploaded_files,
        )

        return redirect(f"{request.path}?saved=1")

    
    
    
    # AI assistance.
    ai_action = request.POST.get("ai_action", "").strip()

    if ai_action:

        instruction = request.POST.get(
            "ai_instruction", ""
        ).strip()

        subject = request.POST.get("subject", "").strip()
        body = request.POST.get("body", "").strip()

        if not instruction:

            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=EmailActivityForm(request.POST),
                    selected_email=selected_email,
                    request=request,
                    error="Please enter an instruction for the AI assistant.",
                ),
            )

        uploaded_files = request.FILES.getlist("attachments")

        try:

            uploaded_files = validate_uploaded_files(
                uploaded_files
            )

            # Get saved attachments, excluding those marked for removal.
            existing_attachments = []

            if selected_email:

                existing_attachments = list(
                    selected_email.attachments.filter(
                        profile=profile,
                        source="email",
                    ).exclude(
                        id__in=request.POST.getlist("remove_attachments")
                    )
                )

            # Validate saved and newly uploaded attachments together.
            validate_email_attachment_total(
                existing_attachments,
                uploaded_files,
            )

            # Create a draft if this is a new email.
            if not selected_email:

                selected_email = Email.objects.create(
                    profile=profile,
                    to=request.POST.getlist("to"),
                    cc=request.POST.getlist("cc"),
                    bcc=request.POST.getlist("bcc"),
                    subject=subject,
                    body=body,
                    status="draft",
                )

            else:

                # Update the selected email details.
                selected_email.to = request.POST.getlist("to")
                selected_email.cc = request.POST.getlist("cc")
                selected_email.bcc = request.POST.getlist("bcc")
                selected_email.subject = subject
                selected_email.body = body
                selected_email.save()

            # Remove attachments selected by the user.
            remove_email_attachments(
                selected_email,
                profile,
                request.POST.getlist("remove_attachments"),
            )

            # Save newly uploaded attachments.
            save_email_attachments(
                selected_email,
                profile,
                uploaded_files,
            )

            # Get all remaining saved attachments.
            existing_attachments = list(
                selected_email.attachments.filter(
                    profile=profile,
                    source="email",
                )
            )

            ai_response = generate_email_assistance(
                instruction=instruction,
                subject=subject,
                body=body,
                attachments=existing_attachments,
            )

        except ValidationError as error:

            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=EmailActivityForm(request.POST),
                    selected_email=selected_email,
                    request=request,
                    error=error.message,
                ),
            )

        except Exception as error:

            print("EMAIL AI ERROR:", error)

            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=EmailActivityForm(request.POST),
                    selected_email=selected_email,
                    request=request,
                    error="Unable to generate an AI response. Please try again.",
                ),
            )
        
        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=EmailActivityForm(request.POST),
                selected_email=selected_email,
                request=request,
                ai_response=json.dumps(ai_response),
                ai_action=ai_action,
                ai_instruction=instruction,
            ),
        )

    # Validate normal email.
    form = EmailActivityForm(
        request.POST,
        request.FILES,
    )

    if not form.is_valid():

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=selected_email,
                request=request,
            ),
        )

    to = form.cleaned_data["to"]
    cc = form.cleaned_data["cc"]
    bcc = form.cleaned_data["bcc"]

    subject = form.cleaned_data["subject"]
    body = form.cleaned_data["body"]

    if not (to or cc or bcc):
        form.add_error(
            None,
            "Please add at least one recipient.",
        )

    if not subject.strip():
        form.add_error(
            "subject",
            "Subject is required.",
        )

    if not body.strip():
        form.add_error(
            "body",
            "Email message cannot be empty.",
        )

    if form.errors:

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=selected_email,
                request=request,
            ),
        )

    uploaded_files = request.FILES.getlist("attachments")

    try:

        uploaded_files = validate_uploaded_files(
            uploaded_files
        )

        existing_attachments = []

        if selected_email:

            existing_attachments = list(
                selected_email.attachments.filter(
                    profile=profile,
                    source="email",
                ).exclude(
                    id__in=request.POST.getlist("remove_attachments")
                )
            )

        validate_email_attachment_total(
            existing_attachments,
            uploaded_files,
        )

    except ValidationError as error:

        form.add_error(None, error.message)

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=selected_email,
                request=request,
            ),
        )


    # Create or update email record.
    email_id = request.POST.get("email_id")

    if email_id:

        email_record = get_object_or_404(
            Email,
            id=email_id,
            profile=profile,
            status__in=["draft", "failed"],
        )

        email_record.to = to
        email_record.cc = cc
        email_record.bcc = bcc
        email_record.subject = subject
        email_record.body = body
        email_record.status = "pending"

        email_record.save()

    else:

        email_record = Email.objects.create(
            profile=profile,
            to=to,
            cc=cc,
            bcc=bcc,
            subject=subject,
            body=body,
            status="pending",
        )

    remove_email_attachments(
        email_record,
        profile,
        request.POST.getlist("remove_attachments"),
    )

    # Send email.
    try:

        save_email_attachments(
            email_record,
            profile,
            uploaded_files,
        )

        attachments_to_send = list(
            email_record.attachments.filter(
                source="email"
            )
        )

        result = send_email(
            user=request.user,
            to=to,
            cc=cc,
            bcc=bcc,
            subject=subject,
            body=body,
            attachments=attachments_to_send,
        )

        email_record.message_id = result.get("id")
        email_record.status = "sent"
        email_record.sent_at = timezone.now()
        email_record.save()

        return redirect(f"{request.path}?sent=1")

    except Exception as error:

        print("EMAIL SEND ERROR:", error)

        email_record.status = "failed"
        email_record.save()

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=email_record,
                request=request,
                error=str(error),
            ),
        )

@login_required
def sent_email_detail(request, email_id):
    """
    Display a sent email in read-only mode.
    """

    email_record = get_object_or_404(
        Email,
        id=email_id,
        profile=request.user.profile,
        status="sent",
    )

    return render(
        request,
        "activity/email_partial/sent_email_details.html",
        {
            "email": email_record,
            "connected_email": get_connected_email(
                request.user
            ),
            "email_detail": True,
        },
    )
