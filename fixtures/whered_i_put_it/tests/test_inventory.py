import tempfile
import threading
import unittest
import json
from pathlib import Path
from urllib.request import Request, urlopen
from domain import Inventory, seed_demo
from pricing import demo_checkout
from app import make_server


class InventoryTests(unittest.TestCase):
    def test_find_passport_by_natural_question(self):
        inventory = Inventory(); seed_demo(inventory)
        result = inventory.search("Where's my passport?")
        self.assertEqual([box['title'] for box in result], ['Travel essentials'])
        self.assertIn('Hall closet', result[0]['location'])

    def test_find_christmas_lights(self):
        inventory = Inventory(); seed_demo(inventory)
        self.assertEqual(inventory.search('Which box has the Christmas lights?')[0]['title'], 'Holiday decorations')

    def test_saved_box_survives_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'inventory.json'
            box = Inventory(path).pack_box('Kitchen', 'Shelf A', ['coffee grinder'], '/assets/travel.svg')
            self.assertEqual(Inventory(path).search('coffee')[0]['id'], box['id'])

    def test_missing_location_rejected(self):
        with self.assertRaises(ValueError):
            Inventory().pack_box('Kitchen', '', ['mugs'], '/assets/travel.svg')

    def test_unknown_item_returns_no_result(self):
        inventory = Inventory(); seed_demo(inventory)
        self.assertEqual(inventory.search('telescope'), [])

    def test_demo_checkout_does_not_claim_payment(self):
        self.assertEqual(demo_checkout()['amount_cents'], 1500)
        self.assertFalse(demo_checkout()['paid'])

    def test_http_photo_search_and_demo_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            server = make_server(0, Path(directory) / 'boxes.json')
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                with urlopen(server.origin + '/api/search?q=passport') as response:
                    self.assertEqual(len(json.load(response)), 1)
                request = Request(server.origin + '/api/checkout-demo', data=b'{}', headers={'Origin': server.origin, 'Content-Type': 'application/json'})
                with urlopen(request) as response:
                    self.assertFalse(json.load(response)['paid'])
            finally:
                server.shutdown(); server.server_close(); thread.join()

    def test_printable_qr_when_dependency_available(self):
        try:
            import qrcode
        except ImportError:
            self.skipTest('Optional qrcode dependency is not installed')
        with tempfile.TemporaryDirectory() as directory:
            server = make_server(0, Path(directory) / 'boxes.json')
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                box_id = server.inventory.boxes[0]['id']
                with urlopen(server.origin + '/qr/' + box_id) as response:
                    self.assertIn(b'<svg', response.read())
            finally:
                server.shutdown(); server.server_close(); thread.join()


if __name__ == '__main__':
    unittest.main()
