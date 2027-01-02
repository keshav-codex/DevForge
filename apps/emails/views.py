from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.utils import timezone

from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)

from allauth.socialaccount.models import SocialAccount

from apps.ai.services import (
    generate_email_draft,
    improve_email,
    summarize_email,
)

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

@login_required
def activity(request):
    """
    Email Activity page.

    Normal email:
        To / Cc / Bcc
        Subject
        Body
        Attachments
        Gmail sending

    AI email:
        AI works independently of recipients.
        Subject, body and attachments are optional context.
    """

    profile = request.user.profile

    connected_email = get_connected_email(
        request.user
    )

    if (
        request.method == "POST"
        and request.POST.get("email_action") == "delete_email"
    ):
        email_id = request.POST.get("email_id")

        email_record = get_object_or_404(
            Email,
            id=email_id,
            profile=profile,
            status__in=["draft", "failed"],
        )

        delete_email_record(email_record, profile)

        return redirect(request.path)


    # =========================================================
    # GET
    # =========================================================

 
    if request.method == "GET":

        draft_id = request.GET.get("draft")
        failed_id = request.GET.get("failed")

        draft = None
        failed_email = None

        if draft_id:
            draft = get_object_or_404(
                Email,
                id=draft_id,
                profile=profile,
                status="draft",
            )

        elif failed_id:
            failed_email = get_object_or_404(
                Email,
                id=failed_id,
                profile=profile,
                status="failed",
            )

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

        selected_email = draft or failed_email
        existing_attachments = (
        selected_email.attachments.filter(source="email")
        if selected_email else []
        )

        form = EmailActivityForm(
            initial={
                "subject": selected_email.subject,
                "body": selected_email.body,
            } if selected_email else None
        )

        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
                "draft": draft,
                "drafts": drafts,
                "failed_emails": failed_emails,
                "failed_email": failed_email,
                "selected_email": selected_email,
                "existing_attachments": existing_attachments,
                "sent_emails": sent_emails,
            },
        )

    # =========================================================
    # SAVE EMAIL DRAFT
    # =========================================================

    if request.POST.get("email_action") == "save_draft":

        form = EmailActivityForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            uploaded_files = request.FILES.getlist(
                "attachments"
            )

            try:
                uploaded_files = validate_uploaded_files(
                    uploaded_files
                )

            except ValidationError as error:

                return render(
                    request,
                    "activity/email.html",
                    {
                        "form": form,
                        "connected_email": connected_email,
                        "error": error.message,
                        "drafts": Email.objects.filter(
                            profile=profile,
                            status="draft",
                        ).order_by("-updated_at"),
                    },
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

            # Save newly uploaded attachments.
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

            return redirect(f"{request.path}?saved=1")

        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
                "drafts": Email.objects.filter(
                    profile=profile,
                    status="draft",
                ).order_by("-updated_at"),
                "error": "Please check the email details.",
            },
        )
    
    # =========================================================
    # CHECK AI ACTION FIRST
    # =========================================================
  

    ai_action = request.POST.get(
        "ai_action",
        "",
    ).strip()

    if ai_action:

        instruction = request.POST.get(
            "ai_instruction",
            "",
        ).strip()

        subject = request.POST.get(
            "subject",
            "",
        ).strip()

        body = request.POST.get(
            "body",
            "",
        ).strip()

        # -----------------------------------------------------
        # AI instruction is the only required AI input.
        # -----------------------------------------------------

        if not instruction:

            return render(
                request,
                "activity/email.html",
                {
                    "form": EmailActivityForm(
                        request.POST
                    ),
                    "connected_email": connected_email,
                    "error": (
                        "Please enter an instruction "
                        "for the AI assistant."
                    ),
                },
            )

        # -----------------------------------------------------
        # Optional files for AI context.
        # -----------------------------------------------------

        uploaded_files = request.FILES.getlist(
            "attachments"
        )

        try:

            uploaded_files = validate_uploaded_files(
                uploaded_files
            )

        except ValidationError as error:

            return render(
                request,
                "activity/email.html",
                {
                    "form": EmailActivityForm(
                        request.POST
                    ),
                    "connected_email": connected_email,
                    "error": error.message,
                },
            )

        # -----------------------------------------------------
        # Run AI.
        # -----------------------------------------------------

        try:

            if ai_action == "draft":

                ai_response = generate_email_draft(
                    instruction=instruction,
                    subject=subject,
                    body=body,
                    attachments=uploaded_files,
                )

            elif ai_action == "improve":

                ai_response = improve_email(
                    instruction=instruction,
                    subject=subject,
                    body=body,
                    attachments=uploaded_files,
                )

            elif ai_action == "summarize":

                ai_response = summarize_email(
                    instruction=instruction,
                    subject=subject,
                    body=body,
                    attachments=uploaded_files,
                )

            else:

                return render(
                    request,
                    "activity/email.html",
                    {
                        "form": EmailActivityForm(
                            request.POST
                        ),
                        "connected_email": connected_email,
                        "error": "Invalid AI action.",
                    },
                )

        except Exception as error:

            print(
                "EMAIL AI ERROR:",
                error,
            )

            return render(
                request,
                "activity/email.html",
                {
                    "form": EmailActivityForm(
                        request.POST
                    ),
                    "connected_email": connected_email,
                    "error": (
                        "Unable to generate an AI response. "
                        "Please try again."
                    ),
                },
            )

        # -----------------------------------------------------
        # AI response is passed to the template.
        # The AI service will return:
        # SUBJECT:
        # BODY:
        # The template/JS will put these values into
        # the subject and body fields.
        # -----------------------------------------------------

        return render(
            request,
            "activity/email.html",
            {
                "form": EmailActivityForm(
                    request.POST
                ),
                "connected_email": connected_email,
                "ai_response": ai_response,
                "ai_action": ai_action,
                "recipient_data": {
                    "to": request.POST.getlist("to"),
                    "cc": request.POST.getlist("cc"),
                    "bcc": request.POST.getlist("bcc"),
                },
            },
        )

    # =========================================================
    # NORMAL EMAIL SEND
    # =========================================================

    form = EmailActivityForm(
        request.POST,
        request.FILES,
    )

    if not form.is_valid():

        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
            },
        )

    # =========================================================
    # EMAIL DATA
    # =========================================================

    to = form.cleaned_data["to"]
    cc = form.cleaned_data["cc"]
    bcc = form.cleaned_data["bcc"]

    subject = form.cleaned_data["subject"]
    body = form.cleaned_data["body"]

    if not (to or cc or bcc):
        form.add_error(
            None,
            "Please add at least one recipient."
        )

    if not subject.strip():
        form.add_error("subject", "Subject is required.")

    if not body.strip():
        form.add_error("body", "Email message cannot be empty.")

    if form.errors:
        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
            },
        )

    # =========================================================
    # FILE VALIDATION
    # =========================================================

    uploaded_files = request.FILES.getlist(
        "attachments"
    )

    try:

        uploaded_files = validate_uploaded_files(
            uploaded_files
        )

    except ValidationError as error:

        form.add_error(
            None,
            error.message,
        )

        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
            },
        )

    # =========================================================
    # CREATE OR UPDATE EMAIL RECORD
    # =========================================================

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

        

    # =========================================================
    # SEND EMAIL
    # =========================================================

    try:

        # SAVE NEW ATTACHMENTS BEFORE SENDING

        for uploaded_file in uploaded_files:

            File.objects.create(
                profile=profile,
                email=email_record,
                source="email",
                file=uploaded_file,
                original_name=uploaded_file.name,
                file_type=(
                    uploaded_file.content_type
                    or ""
                ),
                file_size=uploaded_file.size,
            )

        attachments_to_send = list(
            email_record.attachments.filter(source="email")
        )

        # SEND EMAIL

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

        # SUCCESS

        return render(
            request,
            "activity/email.html",
            {
                "form": EmailActivityForm(),
                "connected_email": connected_email,
                "success": "Email sent successfully.",
            },
        )

    except Exception as error:

        print(
            "EMAIL SEND ERROR:",
            error,
        )

        email_record.status = "failed"
        email_record.save()

        return render(
            request,
            "activity/email.html",
            {
                "form": form,
                "connected_email": connected_email,
                "error": str(error),
            },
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
