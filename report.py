"""Offline report: source is escaped; diagram uses SVG, with separate Mermaid export."""
import html
import base64
import json
from pathlib import Path
from scanner import get_evidence

RISK_LABELS = {
    "whole_request_to_error_tracker": "Full request object sent to error tracker; may include sensitive fields",
    "personal_identifiers_to_analytics": "Personal identifiers sent to analytics",
    "content_to_ai_api": "Transcript or other content sent to an AI API",
}


def esc(value):
    return html.escape(str(value), quote=True)


def anchor(index):
    return f"service-{index}"


def display_data_types(scan, finding):
    """Render the app's own Resend header credential separately; preserve raw findings."""
    auth_names = finding.get("data_reasons", {}).get("Auth tokens", [])
    own_key = (finding["service"] == "Resend" and auth_names
               and set(auth_names) <= {"Authorization", "RESEND_API_KEY"}
               and any("RESEND_API_KEY" in scan.get("sources", {}).get(e["file"], "")
                       for e in finding["evidence"]))
    return ["Service credential (own API key)" if own_key and t == "Auth tokens" else t
            for t in finding["data_types"]]


def mermaid(scan):
    workspace = scan.get("workspace", {}).get("name") or "Scanned repository"
    lines = ['flowchart LR', '  customer["Customer"] --> app[' + json.dumps(esc(workspace)) + ']']
    for i, f in enumerate(scan["findings"]):
        if f["status"] == "active_call":
            # JSON quoting plus HTML entities prevents arbitrary Mermaid syntax from source names.
            label = esc(", ".join(display_data_types(scan, f)))
            lines.append(f'  app -->|"{label}"| s{i}[{json.dumps(f["service"])}]')
    return "\n".join(lines) + "\n"


def svg_diagram(scan):
    active = [(i, f) for i, f in enumerate(scan["findings"]) if f["status"] == "active_call"]
    height = max(210, len(active) * 96 + 30)
    mid = height / 2
    parts = [f'<svg role="img" aria-label="Customer data flows from the app to services with detected calls" viewBox="0 0 1060 {height}" xmlns="http://www.w3.org/2000/svg">',
        '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#6f93b9"/></marker></defs>',
        f'<path d="M170 {mid} H270" class="edge"/>',
        f'<rect x="10" y="{mid - 30}" width="160" height="60" rx="12"/><text x="90" y="{mid + 6}" text-anchor="middle">Customer</text>',
        f'<rect x="275" y="{mid - 35}" width="180" height="70" rx="12"/><text x="365" y="{mid + 6}" text-anchor="middle">Scanned app</text>']
    for n, (index, f) in enumerate(active):
        y = 60 + n * 96
        parts.append(f'<path d="M455 {mid} C530 {mid} 525 {y} 590 {y}" class="edge"/>')
        parts.append(f'<a href="#{anchor(index)}"><rect x="590" y="{y - 24}" width="185" height="48" rx="10"/><text x="682" y="{y + 5}" text-anchor="middle">{esc(f["service"])}</text></a>')
        short = {"Content / transcripts / documents": "Content / transcripts", "Personal identifiers": "Personal identifiers", "Unknown, needs human review": "Unknown — review"}
        for j, kind in enumerate(f["data_types"]):
            parts.append(f'<text class="flow-label" x="795" y="{y - 17 + j * 18}">{esc(short.get(kind, kind))}</text>')
    return "".join(parts) + "</svg>"


def evidence_html(scan, f, index):
    blocks = []
    for n, e in enumerate(f["evidence"]):
        proof = get_evidence(scan, f["service"], e["file"], e["line"])
        code = "\n".join(f'<span class="code-line {"highlight" if row["highlight"] else ""}"><b>{row["line"]:>4}</b> {esc(row["text"])}</span>' for row in proof["lines"])
        reasons = "; ".join(f'{kind}: {", ".join(names)}' for kind, names in e.get("data_reasons", {}).items())
        blocks.append(f'<details id="evidence-{index}-{n}"><summary>Show evidence · {esc(e["file"])}:{e["line"]} <span class="muted">({esc(e["kind"])})</span></summary><pre>{code}</pre>' +
                      (f'<p class="muted">Name-based clues: {esc(reasons)}</p>' if reasons else '') + '</details>')
    return "".join(blocks)


def md_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")



def interactive_document(scan):
    """Inline the app assets and a safely escaped, real scanner snapshot."""
    assets = Path(__file__).resolve().parent / "web"
    font_css = "\n".join("@font-face{font-family:'PT Sans';font-style:normal;font-weight:" + str(weight) + ";font-display:swap;src:url(data:font/ttf;base64," + base64.b64encode((assets / "fonts" / filename).read_bytes()).decode() + ") format('truetype');}" for weight, filename in [(400, "PT_Sans-Web-Regular.ttf"), (700, "PT_Sans-Web-Bold.ttf")])
    font_css += "\n@font-face{font-family:'Space Grotesk';font-style:normal;font-weight:300 700;font-display:swap;src:url(data:font/ttf;base64," + base64.b64encode((assets / "fonts" / "SpaceGrotesk.ttf").read_bytes()).decode() + ") format('truetype');}"
    browser_scanner = "function repositoryScannerSource(){return " + json.dumps((assets.parent / "scanner.py").read_text()).replace("<", "\\u003c") + ";}\nfunction repositoryServiceCatalog(){return " + json.dumps((assets.parent / "services.json").read_text()).replace("<", "\\u003c") + ";}\n"
    data = json.dumps(scan, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return ((assets / "app.html").read_text()
            .replace("__DATAMAP_CSS__", font_css + "\n" + (assets / "app.css").read_text() + "\n" + (assets / "intro.css").read_text() + "\n" + (assets / "journeys.css").read_text() + "\n" + (assets / "explorer.css").read_text())
            .replace("__DATAMAP_JS__", (assets / "vendor/fflate.js").read_text() + "\n" + (assets / "vendor/jspdf.js").read_text() + "\n" + (assets / "vendor/jspdf-autotable.js").read_text() + "\n" + browser_scanner + (assets / "app.js").read_text() + "\n" + (assets / "intro.js").read_text() + "\n" + (assets / "journeys.js").read_text() + "\n" + (assets / "explorer.js").read_text() + "\n" + (assets / "repository.js").read_text() + "\n" + (assets / "report-documents.js").read_text() + "\n" + (assets / "report-pdf.js").read_text())
            .replace("__DATAMAP_DATA__", data))


def generate_report(scan, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    findings = scan["findings"]
    active = [f for f in findings if f["status"] == "active_call"]
    risk_count = sum(len(f["risk_flags"]) for f in active)
    risks = []
    rows = []
    markdown = ["# Service inventory", "", f"Scan `{scan['scan_id']}` · {scan['files_scanned']} files · {scan['elapsed_seconds']:.6f} seconds", "",
                "Static call evidence and heuristic classifications; every result requires human review.", "",
                "| Service | Category | Purpose (guess) | Data sent (heuristic) | Evidence | Confidence | Needs human review | Status | Storage location |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, f in enumerate(findings):
        for risk in f["risk_flags"]:
            risks.append(f'<li><a href="#{anchor(i)}">{esc(f["service"])}</a> — {esc(RISK_LABELS[risk])}</li>')
        badge = "call" if f["status"] == "active_call" else "signal"
        status_label = {"active_call": "Detected call", "declared_but_unused": "Declared but unused", "signal_only": "Signal only — review"}[f["status"]]
        clues = "; ".join(f'{kind}: {", ".join(names)}' for kind, names in f["data_reasons"].items())
        rows.append(f'<tr id="{anchor(i)}"><td><strong>{esc(f["service"])}</strong><br><span class="badge {badge}">{status_label}</span></td>'
                    f'<td>{esc(f["category"])}</td><td>{esc(", ".join(f["data_types"]))}<p class="muted">{esc(clues)}</p></td>'
                    f'<td>{esc(f["purpose"])}</td><td>{esc(f["confidence"])}<br><small>Review: yes</small></td>'
                    f'<td>{evidence_html(scan, f, i)}</td></tr>')
        links = []
        for n, e in enumerate(f["evidence"]):
            # Relative link into the self-contained HTML snapshot is portable and exact.
            links.append(f'[{md_cell(e["file"])}:{e["line"]}](report.html#evidence-{i}-{n})')
        cells = [f["service"], f["category"], f["purpose"], ", ".join(display_data_types(scan, f)), "; ".join(links), f["confidence"], "yes", f["status"], f["storage_location"]]
        markdown.append("| " + " | ".join(md_cell(cell) for cell in cells) + " |")
    markdown += ["", "## Risks found", ""]
    markdown += [f'- **{f["service"]}:** {RISK_LABELS[r]}' for f in active for r in f["risk_flags"]] or ["None flagged by supported rules."]
    markdown += ["", "## Limitations", "", *["- " + x for x in scan["limitations"]], "", scan["confidence_note"]]
    warnings = "".join(f"<li>{esc(w)}</li>" for w in scan["warnings"])
    document = interactive_document(scan)
    files = {"subprocessors.md": "\n".join(markdown) + "\n", "diagram.mmd": mermaid(scan), "report.html": document}
    for name, content in files.items():
        (output / name).write_text(content, encoding="utf-8")
    return {name: str((output / name).resolve()) for name in files}
