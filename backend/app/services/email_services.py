import requests

from app.core.config import settings


def send_email(to_email: str, subject: str, html_content: str):

    data = {
        "secret": settings.google_apps_script_secret,
        "to": to_email,
        "subject": subject,
        "html": html_content,
        "text": "ChatPilot Password Reset OTP"
    }

    response = requests.post(
        settings.google_apps_script_url,
        json=data,
        timeout=30,
        allow_redirects=True
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("success"):
        raise Exception(result.get("message", "Email sending failed"))

    return result["message"]
