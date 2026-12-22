"""CLI fallback uses the identical logged tool implementation as MCP."""
import argparse
import json
from pathlib import Path
from scanner import HERE


def main():
    parser = argparse.ArgumentParser(description="DataMap: deterministic local evidence scanner")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("path")
    evidence = sub.add_parser("evidence")
    evidence.add_argument("service")
    evidence.add_argument("file")
    evidence.add_argument("line", type=int)
    report = sub.add_parser("report")
    report.add_argument("scan_id")
    sub.add_parser("demo", help="Scan the fake NoteWell fixture and generate reports")
    args = parser.parse_args()
    from tools import scan_repo, get_evidence, generate_report
    if args.command == "scan":
        result = scan_repo(args.path)
    elif args.command == "evidence":
        result = get_evidence(args.service, args.file, args.line)
    elif args.command == "report":
        result = generate_report(args.scan_id)
    else:
        scan = scan_repo(str(HERE / "fixtures/notewell"))
        report = generate_report(scan["scan_id"])
        result = {"scan_id": scan["scan_id"], "services": [{"service": f["service"], "status": f["status"]} for f in scan["findings"]],
                  "elapsed_seconds": scan["elapsed_seconds"], "reports": report}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
