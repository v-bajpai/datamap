"""Synthetic source fixture. Do not install its SDKs or run it."""
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def summarize(transcript_text):
    return client.chat.completions.create(
        model="FAKE_MODEL_FOR_STATIC_SCAN",
        messages=[{"role": "user", "content": transcript_text}],
    )


# Previous provider experiment (disabled).
# import anthropic
# client = anthropic.Anthropic(api_key="sk_test_FAKE_ANTHROPIC")
# client.messages.create(messages=[{"content": transcript_text}])
