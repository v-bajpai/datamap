# Where’d I Put It?

A photo-first home inventory and moving-box search prototype.

Photograph a packed box, label its contents, and record its location. Later ask “Where’s my passport?” or “Which box has the Christmas lights?” and get the saved photo and location. Printable QR stickers link to a specific box.

## Run the offline prototype

Python 3.10 or newer:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-demo.txt
    .venv/bin/python app.py

Open http://127.0.0.1:8080. Two synthetic boxes are preloaded. Use the search bar, save another box photo, and print a QR sticker. This local-only server is not deployed. QR links refer to the running localhost prototype.

    .venv/bin/python -m unittest discover -s tests -v

## What is real in demo mode

Box creation, local photo persistence, natural-language keyword search, location lookup, QR generation, and a printable label page work locally. Seed pictures are clearly marked synthetic illustrations. Labels are entered manually in demo mode; there is no AI call. Checkout is a simulation that never collects a card or claims payment.

## Reference integration code for DataMap

The `integrations/` modules contain SDK and HTTP call sites for a later connected version. They are NOT imported by the offline application and contain only fake configuration placeholders:

- OpenAI: photo content sent for visible-object labels.
- Azure Blob Storage: box photos and ownership metadata stored as blobs.
- Supabase: box location, photo URL, owner ID, and content labels indexed for household search.
- Stripe: $15 one-move checkout, plus a separate optional subscription adapter that requires a configured price ID.

DataMap parses these files without importing or executing them. The scan shows static calls, not real network activity. Actual storage regions, service contracts, authentication, document privacy, retention, and access rules are not established by this prototype.

## Business model and validation

Charge $15 per move. An optional household subscription is planned; no subscription price has been chosen. Recruit five people who are moving, try photo capture/search/QR labels, and observe whether they keep using it after unpacking. No participant results or conversion figures have been invented.

All included content is synthetic. This is a separate home-inventory codebase, not a renamed notes application.
