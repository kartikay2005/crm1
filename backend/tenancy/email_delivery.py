"""Fixed-origin identity emails; request hosts never determine link targets."""

from urllib.parse import urlsplit
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from rest_framework.exceptions import APIException


class EmailUnavailable(APIException):
    status_code = 503
    default_detail = "Email delivery is unavailable. Try again later."


def public_link(fragment, token):
    base = settings.CRM_PUBLIC_BASE_URL
    parsed = urlsplit(base)
    if (
        not settings.DEFAULT_FROM_EMAIL
        or not parsed.hostname
        or parsed.query or parsed.fragment
        or (parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "testserver")
        ))
    ):
        raise EmailUnavailable()
    return f"{base}/#{fragment}={token}"


def deliver(subject, body, recipient):
    try:
        sent = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
    except (SMTPException, OSError, ValueError) as exc:
        raise EmailUnavailable() from exc
    if sent != 1:
        raise EmailUnavailable()
