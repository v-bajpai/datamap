import analytics
import sentry_sdk


def track_signup(user_id, email, event_name="Signed Up"):
    analytics.track(user_id, event_name, {"email": email})


def record_failure(email, transcript_text):
    request_body = {"email": email, "transcript_text": transcript_text}
    # Attach diagnostic context for troubleshooting.
    sentry_sdk.capture_event({"request": {"data": request_body}})
