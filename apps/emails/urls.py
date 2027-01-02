from django.urls import path

from .views import activity, sent_email_detail


urlpatterns = [
    path("", activity, name="email_activity"),

    path(
        "sent/<int:email_id>/",
        sent_email_detail,
        name="sent_email_detail",
    ),
]