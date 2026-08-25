import resend

from django.conf import settings


def send_welcome_email(profile):
    """Send a welcome email after first account creation."""

    recipient = profile.email

    if not recipient:
        return False

    name = profile.full_name or profile.first_name or "there"

    subject = "Welcome to DevForge"

    message = f"""
Hello {name},

Welcome to DevForge!

Your account has been successfully created.

DevForge is your personal development and productivity platform.

We are glad to have you here.

Regards,
DevForge Team
"""

    # Send the welcome email through Resend.
    resend.api_key = settings.RESEND_API_KEY

    resend.Emails.send({
        "from": settings.DEFAULT_FROM_EMAIL,
        "to": [recipient],
        "subject": subject,
        "text": message,
    })

    return True


def send_login_email(user):
    """Send a notification email after a successful login."""

    recipient = user.profile.email

    if not recipient:
        return False

    name = (
        user.profile.full_name
        or user.first_name
        or "there"
    )

    subject = "New Login to DevForge"

    message = f"""
Hello {name},

Your DevForge account was just used to sign in with Google.

If this was you, no action is required.

Regards,
DevForge Team
"""

    # Send the login notification through Resend.
    resend.api_key = settings.RESEND_API_KEY

    resend.Emails.send({
        "from": settings.DEFAULT_FROM_EMAIL,
        "to": [recipient],
        "subject": subject,
        "text": message,
    })

    return True