"""Runnable localhost prototype. Integration adapters are intentionally not imported."""
import argparse
import html
import io
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from domain import Inventory, seed_demo
from pricing import demo_checkout

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'web'), **kwargs)

    def respond(self, body, content_type='application/json', status=200):
        data = json.dumps(body).encode() if content_type == 'application/json' else body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header('Content-Type', content_type + (';charset=utf-8' if 'text/' in content_type else ''))
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == '/api/boxes':
            return self.respond(self.server.inventory.boxes)
        if url.path == '/api/search':
            return self.respond(self.server.inventory.search(parse_qs(url.query).get('q', [''])[0]))
        if url.path.startswith('/api/boxes/'):
            box = self.server.inventory.get(url.path.rsplit('/', 1)[-1])
            return self.respond(box or {'error': 'Box not found'}, status=200 if box else 404)
        if url.path.startswith('/qr/'):
            box = self.server.inventory.get(url.path.rsplit('/', 1)[-1])
            if not box:
                return self.respond({'error': 'Box not found'}, status=404)
            try:
                import qrcode
                from qrcode.image.svg import SvgPathImage
                output = io.BytesIO()
                qrcode.make(self.server.origin + '/box/' + box['id'], image_factory=SvgPathImage).save(output)
                return self.respond(output.getvalue(), 'image/svg+xml')
            except ImportError:
                return self.respond({'error': 'Install requirements-demo.txt to generate QR stickers.'}, status=503)
        if url.path.startswith('/label/'):
            box = self.server.inventory.get(url.path.rsplit('/', 1)[-1])
            if not box:
                return self.respond({'error': 'Box not found'}, status=404)
            return self.respond('<!doctype html><title>Box sticker</title><style>body{font:18px sans-serif;padding:40px}article{border:2px solid;padding:24px;width:280px}img{width:220px}</style><article><h1>'+html.escape(box['title'])+'</h1><p>'+html.escape(box['location'])+'</p><img alt="Searchable box QR label" src="/qr/'+box['id']+'"><p>'+box['id']+'</p></article><button onclick="print()">Print sticker</button>', 'text/html')
        if url.path.startswith('/box/'):
            self.path = '/index.html'
        return super().do_GET()

    def do_POST(self):
        if self.headers.get('Origin') not in {self.server.origin, f'http://localhost:{self.server.server_port}'}:
            return self.respond({'error': 'Use this local prototype to make changes.'}, status=403)
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 400000:
                raise ValueError('Request must be under 400 KB.')
            data = json.loads(self.rfile.read(length))
            if self.path == '/api/boxes':
                box = self.server.inventory.pack_box(data.get('title', ''), data.get('location', ''), data.get('labels', []), data.get('photo', ''))
                return self.respond(box, status=201)
            if self.path == '/api/checkout-demo':
                return self.respond(demo_checkout())
            return self.respond({'error': 'Unknown endpoint'}, status=404)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self.respond({'error': str(exc)}, status=400)


def make_server(port=8080, path=None):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.inventory = Inventory(path or ROOT / '.local' / 'inventory.json')
    seed_demo(server.inventory)
    server.origin = f'http://127.0.0.1:{server.server_port}'
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    server = make_server(args.port)
    print('Where’d I Put It? '+server.origin, flush=True)
    print('Offline demo: labels are entered manually. No AI or payment API calls.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
