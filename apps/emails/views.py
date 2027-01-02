
import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.ai.services import generate_email_assistance

from apps.emails.forms import EmailActivityForm
from apps.emails.helpers import (
    delete_email_record,
    get_connected_email,
    get_email_context,
    get_selected_email,
    remove_email_attachments,
    save_email_attachments,
    validate_email_attachments,
)
from apps.emails.models import Email
from apps.emails.services import send_email


@login_required
def activity(request):
    """
    Email Activity page.
    """

    profile = request.user.profile

    connected_email = get_connected_email(request.user)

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

    # Restore selected draft or failed email during POST.
    selected_email = None

    if request.method == "POST":
        selected_email = get_selected_email(
            profile,
            request.POST.get("email_id"),
        )

    # Display Email Activity page.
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

        form = EmailActivityForm(request.POST)

        if not form.is_valid():
            return JsonResponse({
                "saved": False,
                "error": "Please check the recipient email addresses.",
            })

        to = form.cleaned_data["to"]
        cc = form.cleaned_data["cc"]
        bcc = form.cleaned_data["bcc"]

        subject = form.cleaned_data["subject"].strip()
        body = form.cleaned_data["body"].strip()

        # Do not create an empty draft.
        if not any([to, cc, bcc, subject, body]) and not selected_email:
            return JsonResponse({
                "saved": False,
            })

        if selected_email:
            email_record = selected_email

            email_record.to = to
            email_record.cc = cc
            email_record.bcc = bcc
            email_record.subject = subject
            email_record.body = body

        else:
            email_record = Email(
                profile=profile,
                to=to,
                cc=cc,
                bcc=bcc,
                subject=subject,
                body=body,
                status="draft",
            )

        email_record.save()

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

        uploaded_files = request.FILES.getlist("attachments")

        remove_ids = request.POST.getlist("remove_attachments")

        try:
            existing_attachments = []

            if selected_email:
                existing_attachments = list(
                    selected_email.attachments.filter(
                        profile=profile,
                        source="email",
                    ).exclude(
                        id__in=remove_ids
                    )
                )

            uploaded_files = validate_email_attachments(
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
                    error=error.messages[0],
                ),
            )

        # Update the selected draft or failed email.
        if selected_email:
            email_record = selected_email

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
            remove_ids,
        )

        save_email_attachments(
            email_record,
            profile,
            uploaded_files,
        )

        return redirect(f"{request.path}?saved=1")

    # AI email assistance.
    ai_action = request.POST.get("ai_action", "").strip()

    if ai_action:

        form = EmailActivityForm(
            request.POST,
            request.FILES,
        )

        instruction = request.POST.get(
            "ai_instruction",
            "",
        ).strip()

        if not instruction:
            return render(
                request,
                "activity/email.html",
                get_email_context(
                    profile,
                    connected_email,
                    form=form,
                    selected_email=selected_email,
                    request=request,
                    error=(
                        "Please enter an instruction "
                        "for the AI assistant."
                    ),
                    ai_instruction=instruction,
                    ai_action=ai_action,
                ),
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
                    ai_instruction=instruction,
                    ai_action=ai_action,
                ),
            )

        to = form.cleaned_data["to"]
        cc = form.cleaned_data["cc"]
        bcc = form.cleaned_data["bcc"]

        subject = form.cleaned_data["subject"].strip()
        body = form.cleaned_data["body"].strip()

        uploaded_files = request.FILES.getlist("attachments")

        remove_ids = request.POST.getlist("remove_attachments")

        try:
            existing_attachments = []

            if selected_email:
                existing_attachments = list(
                    selected_email.attachments.filter(
                        profile=profile,
                        source="email",
                    ).exclude(
                        id__in=remove_ids
                    )
                )

            uploaded_files = validate_email_attachments(
                existing_attachments,
                uploaded_files,
            )

            # Create a draft for a new email.
            if not selected_email:
                selected_email = Email.objects.create(
                    profile=profile,
                    to=to,
                    cc=cc,
                    bcc=bcc,
                    subject=subject,
                    body=body,
                    status="draft",
                )

            else:
                selected_email.to = to
                selected_email.cc = cc
                selected_email.bcc = bcc
                selected_email.subject = subject
                selected_email.body = body
                selected_email.save()

            # Update attachments.
            remove_email_attachments(
                selected_email,
                profile,
                remove_ids,
            )

            save_email_attachments(
                selected_email,
                profile,
                uploaded_files,
            )

            existing_attachments = list(
                selected_email.attachments.filter(
                    profile=profile,
                    source="email",
                )
            )

            # Generate AI assistance.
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
                    form=form,
                    selected_email=selected_email,
                    request=request,
                    error=error.messages[0],
                    ai_instruction=instruction,
                    ai_action=ai_action,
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
                    form=form,
                    selected_email=selected_email,
                    request=request,
                    error=(
                        "Unable to generate an AI response. "
                        "Please try again."
                    ),
                    ai_instruction=instruction,
                    ai_action=ai_action,
                ),
            )

        return render(
            request,
            "activity/email.html",
            get_email_context(
                profile,
                connected_email,
                form=form,
                selected_email=selected_email,
                request=request,
                ai_response=json.dumps(ai_response),
                ai_action=ai_action,
                ai_instruction=instruction,
            ),
        )

    # Normal email sending.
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

    # Check required fields before sending.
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

    remove_ids = request.POST.getlist("remove_attachments")

    try:
        existing_attachments = []

        if selected_email:
            existing_attachments = list(
                selected_email.attachments.filter(
                    profile=profile,
                    source="email",
                ).exclude(
                    id__in=remove_ids
                )
            )

        uploaded_files = validate_email_attachments(
            existing_attachments,
            uploaded_files,
        )

    except ValidationError as error:
        form.add_error(None, error.messages[0])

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
    if selected_email:
        email_record = selected_email

        email_record.to = to
        email_record.cc = cc
        email_record.bcc = bcc
        email_record.subject = subject
        email_record.body = body
        email_record.status = "pending"

    else:
        email_record = Email(
            profile=profile,
            to=to,
            cc=cc,
            bcc=bcc,
            subject=subject,
            body=body,
            status="pending",
        )

    email_record.save()

    # Remove attachments selected by the user.
    remove_email_attachments(
        email_record,
        profile,
        remove_ids,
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
                profile=profile,
                source="email",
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
