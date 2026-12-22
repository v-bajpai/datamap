"""Synthetic product event. Never executed by DataMap."""
from posthog import Posthog

product_analytics = Posthog("FAKE_CEDAR_DEMO_KEY", host="https://us.i.posthog.com")


def record_workspace_created(user_id, email, workspace_id):
    return product_analytics.capture(
        user_id,
        "Workspace Created",
        properties={"email": email, "workspace_id": workspace_id},
    )
