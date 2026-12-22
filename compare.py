"""Score actual answers; no fabricated baseline or assumed manual duration.

Answers are JSON: {"recorded": true, "services": [{"service": "OpenAI",
"data_types": [...], "evidence": [{"file": "summarizer.py", "line": 9}]}]}.
Only active recipient claims belong in services; declarations go in a separate field.
An exported scan.json is also accepted directly as the with-tool answer.
"""
import argparse
import json
from pathlib import Path
from scanner import HERE


def claims(answer):
    if "findings" in answer and "scan_id" in answer:
        return [f for f in answer["findings"] if f["status"] == "active_call"]
    if answer.get("recorded") is not True:
        raise ValueError("Answer has not been recorded. Set recorded=true only after saving a real answer.")
    rows = answer.get("services")
    if not isinstance(rows, list) or any(not isinstance(row, dict) or not isinstance(row.get("service"), str) for row in rows):
        raise ValueError("services must be a list of objects, each with a service name.")
    return rows


def score(answer, key):
    rows = claims(answer)
    canonical = {name.casefold(): name for name in key["active_services"]}
    actual = {canonical.get(row["service"].strip().casefold(), row["service"].strip()) for row in rows}
    expected = set(key["active_services"])
    found, missed, invented = actual & expected, expected - actual, actual - expected
    return {"found_count": len(found), "missed_count": len(missed), "invented_count": len(invented),
            "found": sorted(found), "missed": sorted(missed), "invented": sorted(invented),
            "precision": len(found) / len(actual) if actual else 0.0,
            "recall": len(found) / len(expected) if expected else 0.0}


def unverified(answer, scan):
    """Flag structured claims that exceed the scan; this is not free-prose fact checking."""
    index = {f["service"].casefold(): f for f in scan["findings"] if f["status"] == "active_call"}
    flags = []
    for row in claims(answer):
        service = row["service"]
        finding = index.get(service.strip().casefold())
        if not finding:
            flags.append(f"{service}: active service not returned by tool")
            continue
        for kind in row.get("data_types", []):
            if kind not in finding["data_types"]:
                flags.append(f"{service}: unsupported data type {kind}")
        proofs = row.get("evidence", [])
        if not proofs:
            flags.append(f"{service}: missing code evidence")
        for e in proofs:
            if not any(e.get("file") == p["file"] and e.get("line") == p["line"] for p in finding["evidence"]):
                flags.append(f"{service}: unsupported evidence {e.get('file')}:{e.get('line')}")
        region = row.get("storage_location")
        if region and region != "Not determinable from code":
            flags.append(f"{service}: storage-location claim is unverified")
        for field in ("category", "purpose", "confidence", "needs_human_review", "status"):
            if field in row and row[field] != finding[field]:
                flags.append(f"{service}: unsupported {field} claim")
        for field in ("risk_flags",):
            for value in row.get(field, []):
                if value not in finding[field]:
                    flags.append(f"{service}: unsupported {field} value {value}")
        known = set(finding) | {"raw_answer"}
        for field in set(row) - known:
            flags.append(f"{service}: extra field {field} is unverified")
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("without_plugin", type=Path)
    parser.add_argument("with_plugin", type=Path)
    parser.add_argument("--scan", type=Path, default=HERE / "artifacts/scan.json")
    parser.add_argument("--manual-seconds", type=float)
    args = parser.parse_args()
    if args.manual_seconds is not None and args.manual_seconds < 0:
        parser.error("manual-seconds must be nonnegative")
    try:
        baseline = json.loads(args.without_plugin.read_text())
        enhanced = json.loads(args.with_plugin.read_text())
        scan = json.loads(args.scan.read_text())
        key = json.loads((HERE / "fixtures/answer_key.json").read_text())
        result = {"without_plugin": score(baseline, key), "with_plugin": score(enhanced, key),
                  "unverified_with_plugin_claims": unverified(enhanced, scan),
                  "free_prose_status": "Unverified: raw prose is preserved but not semantically checked. Review any claims outside the structured fields manually.",
                  "scan_seconds": scan["elapsed_seconds"], "manual_seconds": args.manual_seconds,
                  "method": "Unique active service names scored against synthetic ground truth. No semantic grading of raw prose."}
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    for name in ("without_plugin", "with_plugin"):
        s = result[name]
        print(f"{name}: found={s['found_count']} missed={s['missed_count']} invented={s['invented_count']} precision={s['precision']:.3f} recall={s['recall']:.3f}")
        print(f"  Found: {s['found']}; Missed: {s['missed']}; Invented: {s['invented']}")
    print("Unverified with-plugin claims:", result["unverified_with_plugin_claims"])
    print(result["free_prose_status"])
    print(f"Scan: {result['scan_seconds']:.6f}s; manual: {args.manual_seconds if args.manual_seconds is not None else 'Not measured'}")
    destination = HERE / "artifacts/comparison.json"
    destination.write_text(json.dumps(result, indent=2) + "\n")
    note = ["# DataMap — measured before / after", "", "Manual process: search dependency files, configuration, SDK calls and raw HTTP domains; open each call and inspect its arguments.", "",
            f"Manual search: {args.manual_seconds:.3f} seconds (user supplied)." if args.manual_seconds is not None else "Manual search: Not measured.",
            f"Deterministic scan: {scan['elapsed_seconds']:.6f} seconds. Report generation and AI explanation are excluded.", "",
            "| Answer | Found | Missed | Invented | Precision | Recall |", "| --- | --- | --- | --- | --- | --- |"]
    for name in ("without_plugin", "with_plugin"):
        s = result[name]
        note.append(f"| {name} | {s['found_count']} | {s['missed_count']} | {s['invented_count']} | {s['precision']:.3f} | {s['recall']:.3f} |")
    note += ["", "Unverified structured claims: " + json.dumps(result["unverified_with_plugin_claims"]), "", "This is one synthetic fixture, not evidence of general accuracy. An unaided AI may perform equally well."]
    (HERE / "before_after.md").write_text("\n".join(note) + "\n")
    print("Saved artifacts/comparison.json and before_after.md")


if __name__ == "__main__":
    main()
