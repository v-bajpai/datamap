import os
import requests


def send_welcome(email, name):
    # Raw HTTP integration, without a Resend SDK dependency.
    return requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"]},
        json={"from": "demo@notewell.invalid", "to": email,
              "subject": "Synthetic welcome", "html": name},
        timeout=5,
    )
