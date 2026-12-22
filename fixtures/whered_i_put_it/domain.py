"""Local home inventory. No notes, transcripts, or external API calls."""
import json
import re
from pathlib import Path
from uuid import uuid4


class Inventory:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.boxes = json.loads(self.path.read_text()) if self.path and self.path.exists() else []

    def save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.boxes, indent=2))
            temporary.replace(self.path)

    def pack_box(self, title, location, labels, photo):
        title, location = str(title).strip(), str(location).strip()
        if not isinstance(labels, list):
            raise ValueError('Item labels must be a list.')
        labels = sorted({str(label).strip().lower() for label in labels if str(label).strip()})
        if not title or not location or not labels:
            raise ValueError('Give the box a name, a location, and at least one item label.')
        if not photo or not (photo.startswith('/assets/') or photo.startswith(('data:image/png;base64,', 'data:image/jpeg;base64,', 'data:image/webp;base64,'))):
            raise ValueError('Choose a PNG, JPG or WebP photo.')
        if len(photo) > 350000 or len(labels) > 40:
            raise ValueError('Use a smaller photo or fewer labels.')
        box = {'id': uuid4().hex[:10], 'title': title[:80], 'location': location[:160], 'labels': labels, 'photo': photo}
        self.boxes.append(box)
        self.save()
        return box

    def get(self, box_id):
        return next((box for box in self.boxes if box['id'] == box_id), None)

    def search(self, question):
        ignored = {'where', 'wheres', 'is', 'are', 'my', 'the', 'which', 'box', 'has', 'in', 'a', 'i', 'put', 'it'}
        words = [word for word in re.findall(r'[a-z0-9]+', question.lower().replace("'", '')) if word not in ignored]
        if not words:
            return list(self.boxes)
        matches = []
        for box in self.boxes:
            text = ' '.join([box['title'], box['location'], *box['labels']]).lower()
            score = sum(word in text for word in words)
            if score:
                matches.append((score, box))
        return [box for _, box in sorted(matches, key=lambda row: -row[0])]


def seed_demo(inventory):
    if inventory.boxes:
        return
    inventory.pack_box('Travel essentials', 'Hall closet · top shelf · blue suitcase', ['passport sleeve', 'travel adapter', 'luggage tags'], '/assets/travel.svg')
    inventory.pack_box('Holiday decorations', 'Garage · shelving unit B · box 04', ['christmas lights', 'ornaments', 'extension cord'], '/assets/holiday.svg')
