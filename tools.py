"""Shared tool boundary: scoped reads, captured evidence, persistence, full call log."""
import functools
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import scanner
import report

HERE = scanner.HERE
ARTIFACTS = Path(os.environ.get("DATAMAP_ARTIFACTS", str(HERE / "artifacts"))).resolve()
ALLOWED_ROOT = Path(os.environ.get("DATAMAP_ALLOWED_ROOT", str(HERE / "fixtures/notewell"))).resolve()


def logged(function):
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        import inspect
        inputs = dict(inspect.signature(function).bind(*args, **kwargs).arguments)
        entry = {"timestamp": datetime.now(timezone.utc).isoformat(), "tool": function.__name__,
                 "input": inputs, "transport": os.environ.get("DATAMAP_TRANSPORT", "cli")}
        try:
            result = function(*args, **kwargs)
            entry["output"] = result
        except Exception as exc:
            entry["error"] = {"type": type(exc).__name__, "message": str(exc)}
            raise
        finally:
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            with (ARTIFACTS / "tool_calls.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(entry, ensure_ascii=True) + "\n")
        return result
    return wrapper


def load_scan(scan_id):
    if not re.fullmatch(r"[a-f0-9]{16}", scan_id):
        raise ValueError("Invalid scan_id. Use the ID returned by scan_repo.")
    path = ARTIFACTS / "scans" / f"{scan_id}.json"
    if not path.is_file():
        raise ValueError("Unknown scan_id. Run scan_repo first.")
    return json.loads(path.read_text())


@logged
def scan_repo(path_or_url: str) -> dict:
    """Scan a local directory within DATAMAP_ALLOWED_ROOT. Do not infer additional services."""
    if "://" in path_or_url:
        raise ValueError("Only local folders are supported; GitHub URL scanning is cut from this demo.")
    root = Path(path_or_url).expanduser().resolve(strict=True)
    if not root.is_relative_to(ALLOWED_ROOT):
        raise ValueError(f"Repository must be inside configured allowed root: {ALLOWED_ROOT}")
    scan = scanner.scan_repo(root)
    scans = ARTIFACTS / "scans"
    scans.mkdir(parents=True, exist_ok=True)
    (scans / f'{scan["scan_id"]}.json').write_text(json.dumps(scan, indent=2) + "\n")
    (ARTIFACTS / "scan.json").write_text(json.dumps(scan, indent=2) + "\n")
    (ARTIFACTS / "latest_scan_id.txt").write_text(scan["scan_id"])
    return {key: value for key, value in scan.items() if key != "sources"}


@logged
def get_evidence(service: str, file: str, line: int) -> dict:
    """Return the exact saved source snippet for a finding in the latest scan, highlighting line."""
    latest = ARTIFACTS / "latest_scan_id.txt"
    if not latest.exists():
        raise ValueError("Run scan_repo first.")
    return scanner.get_evidence(load_scan(latest.read_text().strip()), service, file, line)


@logged
def generate_report(scan_id: str) -> dict:
    """Write offline report.html, subprocessors.md, and diagram.mmd from a saved scan only."""
    return report.generate_report(load_scan(scan_id), ARTIFACTS)
