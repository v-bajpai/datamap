"""Reference vision adapter. Not imported by the offline demo."""
import json
from openai import OpenAI

vision_client = OpenAI(api_key='FAKE_REPLACE_BEFORE_ANY_REAL_USE')


def identify_stored_objects(photo_content):
    response = vision_client.responses.create(
        model='FAKE_VISION_MODEL',
        input=[{
            'role': 'user',
            'content': [
                {'type': 'input_text', 'text': 'List visible household objects as JSON labels. Do not guess hidden contents or read identity document numbers.'},
                {'type': 'input_image', 'image_url': photo_content},
            ],
        }],
    )
    labels = json.loads(response.output_text)['labels']
    return [str(label)[:60] for label in labels[:40]]
