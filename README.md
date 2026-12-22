# DataMap

![DataMap's Explore page: an app connected to the services that receive its data](docs/cover.jpg)

DataMap scans an app's source code and maps which outside services receive user data, with the exact file and line as evidence for every finding.

Built by Vedika Bajpai and Raveena Ananth for the OpenAI Student Collective × Startup Shell Hackathon (December 2026), where it was one of six teams invited to the final showcase.

## What's here

| Path | What it is |
| --- | --- |
| `scanner.py`, `services.json` | The deterministic scanner and the list of services it recognizes |
| `cli.py` | Command line interface |
| `mcp_server.py`, `tools.py` | MCP server exposing the same tools to an AI assistant |
| `app_server.py`, `web/` | Local web app |
| `report.py` | Report and diagram generation |
| `site/`, `hosted/` | Landing page and static hosted demo |
| `fixtures/` | Fake sample apps used for demos and tests. Every key in them is a placeholder. |

## Run it

The scanner, CLI and reports use only the Python standard library.

```bash
python3 cli.py demo
```

```bash
python3 cli.py scan path/to/your/app
```

```bash
python3 app_server.py
```

The MCP server needs one dependency:

```bash
pip install -r requirements.txt
```
