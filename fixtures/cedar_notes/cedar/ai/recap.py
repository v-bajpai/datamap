"""Synthetic recap flow. Never executed by DataMap."""
from anthropic import Anthropic

recap_client = Anthropic(api_key="FAKE_CEDAR_DEMO_KEY")


def create_meeting_recap(meeting_transcript):
    return recap_client.messages.create(
        model="FAKE_CEDAR_DEMO_MODEL",
        max_tokens=160,
        messages=[{"role": "user", "content": meeting_transcript}],
    )
