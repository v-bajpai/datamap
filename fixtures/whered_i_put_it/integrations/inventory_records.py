"""Reference household Data API adapter. Not imported by the offline demo."""
import requests


def index_packed_box(box_id, owner_user_id, location, photo_url, content_labels):
    record = {
        'box_id': box_id,
        'owner_user_id': owner_user_id,
        'location': location,
        'photo_url': photo_url,
        'content_labels': content_labels,
    }
    return requests.post(
        'https://fake-household.supabase.co/rest/v1/packed_boxes',
        headers={'apikey': 'FAKE_DEMO_KEY', 'Authorization': 'Bearer FAKE_DEMO_KEY'},
        json=record,
        timeout=10,
    )
