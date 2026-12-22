"""Deterministic, read-only static scanner. Never imports the scanned project."""
import ast
import hashlib
import io
import json
import re
import time
import tokenize
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
UNKNOWN = "Unknown, needs human review"
LIMITATIONS = [
    "Only sees code; cannot see manual CSV sharing, email, Zapier, spreadsheets, or vendor contracts.",
    "Static call sites do not prove execution in production or exhaustive data flow.",
    "Name-based classification can be wrong; generic variables remain Unknown.",
    "Python call tracing is limited to local assignments and known catalog methods; wrappers, dynamic URLs, branches, shadowing, and multi-layer flow may be missed or ambiguous.",
    "Other languages have dependency/config signals only; no confirmed call tracing.",
    "Storage location: Not determinable from code. No legal compliance or certification claim.",
    "Human review is required before sharing with a customer. Evidence snapshots may contain sensitive source.",
]
EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__", "artifacts", "dist", "build"}
MANIFESTS = {"package.json", "requirements.txt", "pyproject.toml", "Gemfile", "go.mod"}
CODE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".rb", ".go", ".json", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".env"}
RULES = {
    "Personal identifiers": re.compile(r"(^|_)(email|name|phone|address|user_id|customer_id)($|_)"),
    "Content / transcripts / documents": re.compile(r"(^|_)(transcript|transcripts|document|documents|messages|content|health|diagnosis|medical|patient)($|_)"),
    "Payment data": re.compile(r"(^|_)(payment|card|amount|currency|receipt|billing)($|_)"),
    "Auth tokens": re.compile(r"(^|_)(token|api_key|authorization|secret|password)($|_)"),
    "Usage events": re.compile(r"(^|_)(event|events|event_name|properties)($|_)"),
}


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else ""
    return ""


def source_names(node):
    """Use variable/attribute names and payload keys, never arbitrary string values."""
    result = set()
    for part in ast.walk(node):
        if isinstance(part, ast.Name):
            result.add(part.id)
        elif isinstance(part, ast.Attribute):
            result.add(part.attr)
        elif isinstance(part, ast.keyword) and part.arg:
            result.add(part.arg)
        elif isinstance(part, ast.Dict):
            result.update(k.value for k in part.keys if isinstance(k, ast.Constant) and isinstance(k.value, str))
    return result


def classify(names):
    reasons = {}
    for kind, pattern in RULES.items():
        matched = sorted(n for n in names if pattern.search(re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()))
        if kind == "Personal identifiers":
            # Names of events/files/models are not names of people.
            matched = [n for n in matched if not re.search(r"(?:event|file|model|function|bucket|service|column)_name$", n, re.I)]
        if kind == "Auth tokens":
            # Payment tokens are payment data, not evidence of authentication credentials.
            matched = [n for n in matched if not re.search(r"payment|card|billing", n, re.I)]
        if matched:
            reasons[kind] = matched
    return sorted(reasons) or [UNKNOWN], reasons


def risk_flags(service, data_types, names):
    risks = []
    if service["category"] == "Error tracking" and any(re.search(r"(^|_)(request_body|payload|body|request|user_object)($|_)", n.lower()) for n in names):
        risks.append("whole_request_to_error_tracker")
    if service["category"] == "Analytics" and "Personal identifiers" in data_types:
        risks.append("personal_identifiers_to_analytics")
    if service["category"] == "AI API" and "Content / transcripts / documents" in data_types:
        risks.append("content_to_ai_api")
    return risks


class PythonScanner(ast.NodeVisitor):
    def __init__(self, tree, catalog, add_signal, add_call):
        self.catalog, self.add_signal, self.add_call = catalog, add_signal, add_call
        self.symbols = {}  # name -> (canonical imported name, service, bound client)
        self.assignments = {}  # preceding, local assignments only
        self.tree = tree

    def resolve(self, node):
        if isinstance(node, ast.Call):
            return self.resolve(node.func)
        name = dotted(node)
        if not name:
            return None
        root, *tail = name.split(".")
        if root in self.symbols:
            canonical, service, bound = self.symbols[root]
            return (".".join([canonical] + tail), service, bound)
        return None

    def imported(self, canonical, local, line):
        for service in self.catalog:
            if any(canonical == p or canonical.startswith(p + ".") for p in service["imports"]):
                self.symbols[local] = (canonical, service, False)
                self.add_signal(service, "import", line)
                return

    def visit_Import(self, node):
        for alias in node.names:
            self.imported(alias.name, alias.asname or alias.name.split(".")[0], node.lineno)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self.imported(f"{node.module}.{alias.name}", alias.asname or alias.name, node.lineno)

    def constructor(self, call):
        resolved = self.resolve(call.func)
        if not resolved:
            return None
        canonical, service, _ = resolved
        method = canonical.split(".")[-1]
        for pattern in service["constructors"]:
            if ":" in pattern:
                method_name, literal = pattern.split(":", 1)
                if method == method_name and call.args and isinstance(call.args[0], ast.Constant) and call.args[0].value == literal:
                    return canonical, service, True
            elif method == pattern:
                return canonical, service, True
        return None

    def visit_Assign(self, node):
        self.visit(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                resolved = self.constructor(node.value) if isinstance(node.value, ast.Call) else self.resolve(node.value)
                if resolved:
                    self.symbols[target.id] = resolved
                else:
                    self.symbols.pop(target.id, None)
                self.assignments[target.id] = node.value

    def visit_AnnAssign(self, node):
        if node.value is not None:
            proxy = ast.Assign(targets=[node.target], value=node.value, lineno=node.lineno)
            self.visit_Assign(proxy)

    def visit_FunctionDef(self, node):
        old_symbols, old_assignments = self.symbols.copy(), self.assignments.copy()
        # Parameters shadow globals with the same name.
        for arg in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs, node.args.vararg, node.args.kwarg]:
            if arg:
                self.symbols.pop(arg.arg, None)
                self.assignments.pop(arg.arg, None)
        for child in node.body:
            self.visit(child)
        self.symbols, self.assignments = old_symbols, old_assignments

    visit_AsyncFunctionDef = visit_FunctionDef

    def expanded_names(self, node, seen=None):
        seen = set() if seen is None else seen
        names = source_names(node)
        for name in list(names):
            if name in self.assignments and name not in seen:
                seen.add(name)
                names |= self.expanded_names(self.assignments[name], seen)
        return names

    def visit_Call(self, node):
        # Raw HTTP detection requires a literal URL passed to a recognized HTTP method.
        function = dotted(node.func)
        resolved_http = self.http_aliases.get(function.split(".")[0], "") + "." + ".".join(function.split(".")[1:])
        http_methods = {"post", "put", "patch", "get", "delete", "request"}
        if resolved_http.split(".")[0] in {"requests", "httpx", "urllib"} and function.split(".")[-1] in http_methods | {"urlopen", "Request"}:
            for argument in [*node.args, *(kw.value for kw in node.keywords if kw.arg == "url")]:
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                    host = urlparse(argument.value).hostname or ""
                    for service in self.catalog:
                        if any(host == d or host.endswith("." + d) for d in service["domains"]):
                            self.add_call(service, node, "http_call", self.argument_names(node))
        resolved = self.resolve(node.func)
        if resolved and not self.constructor(node):
            canonical, service, bound = resolved
            if any(canonical == method or canonical.endswith("." + method) for method in service["calls"]):
                self.add_call(service, node, "sdk_call", self.argument_names(node))
        self.generic_visit(node)

    def argument_names(self, node):
        names = set()
        for argument in node.args:
            names |= self.expanded_names(argument)
        for kw in node.keywords:
            if kw.arg:
                names.add(kw.arg)
            names |= self.expanded_names(kw.value)
        return names

    def run(self):
        self.http_aliases = {}
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in {"requests", "httpx", "urllib.request"}:
                        self.http_aliases[alias.asname or alias.name.split(".")[0]] = alias.name
        self.visit(self.tree)


def scan_repo(path):
    started = time.perf_counter()
    root = Path(path).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Input must be a local directory; GitHub cloning is out of scope.")
    catalog = json.loads((HERE / "services.json").read_text())
    findings, sources, warnings = {}, {}, []

    def record(service, kind, file, line, node=None, names=None):
        finding = findings.setdefault(service["name"], {
            "service": service["name"], "category": service["category"], "purpose": service["purpose"],
            "status": "signal_only", "confidence": "Low", "needs_human_review": True,
            "storage_location": "Not determinable from code", "data_types": [], "data_reasons": {},
            "risk_flags": [], "evidence": [],
        })
        evidence = {"file": file, "line": line, "end_line": getattr(node, "end_lineno", line), "kind": kind}
        if node:
            data_types, reasons = classify(names)
            evidence.update(data_types=data_types, data_reasons=reasons, variable_names=sorted(names))
            finding["status"] = "active_call"
            finding["confidence"] = "Medium" if UNKNOWN in data_types else "High"
            finding["data_types"] = sorted(set(finding["data_types"]) | set(data_types))
            for key, values in reasons.items():
                finding["data_reasons"][key] = sorted(set(finding["data_reasons"].get(key, [])) | set(values))
            finding["risk_flags"] = sorted(set(finding["risk_flags"]) | set(risk_flags(service, data_types, names)))
            evidence["risk_flags"] = risk_flags(service, data_types, names)
        if evidence not in finding["evidence"]:
            finding["evidence"].append(evidence)

    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in EXCLUDED for part in rel.parts) or path.is_symlink() or not path.is_file():
            continue
        # A directory symlink must never permit traversal outside the scanned root.
        if not path.resolve().is_relative_to(root):
            continue
        if path.name == "answer_key.json":
            continue
        if path.name not in MANIFESTS and path.suffix not in CODE_SUFFIXES and not path.name.startswith(".env"):
            continue
        if path.stat().st_size > 512_000:
            warnings.append(f"Skipped large file: {rel}")
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError) as exc:
            warnings.append(f"Unreadable file: {rel}: {type(exc).__name__}")
            continue
        file = rel.as_posix()
        sources[file] = source
        lines = source.splitlines()
        if path.name in MANIFESTS:
            for line_no, line in enumerate(lines, 1):
                clean = line.split("#", 1)[0]
                for service in catalog:
                    if any(re.search(r"(?<![\w@/-])" + re.escape(dep) + r"(?![\w/-])", clean, re.I) for dep in service["dependencies"]):
                        record(service, "dependency", file, line_no)
        if path.suffix == ".py":
            try:
                tree = ast.parse(source)
            except SyntaxError as exc:
                warnings.append(f"Python parse failure: {file}:{exc.lineno}; no calls inferred")
                continue
            # tokenize excludes comments; docstring nodes are excluded from config/domain signals.
            doc_lines = set()
            for item in ast.walk(tree):
                if isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str):
                    doc_lines.update(range(item.lineno, item.end_lineno + 1))
            signal_lines = {}
            for tok in tokenize.generate_tokens(io.StringIO(source).readline):
                if tok.type in {tokenize.NAME, tokenize.STRING} and tok.start[0] not in doc_lines:
                    signal_lines.setdefault(tok.start[0], []).append(tok.string)
            engine = PythonScanner(tree, catalog,
                lambda service, kind, line: record(service, kind, file, line),
                lambda service, node, kind, names: record(service, kind, file, node.lineno, node, names))
            engine.run()
            signal_lines = {line: " ".join(tokens) for line, tokens in signal_lines.items()}
        else:
            signal_lines = {i: line.split("#", 1)[0].split("//", 1)[0] for i, line in enumerate(lines, 1) if not line.lstrip().startswith(("#", "//", "*", "/*"))}
        for line_no, line in signal_lines.items():
            for service in catalog:
                if any(re.search(r"\b" + re.escape(env) + r"\b", line) for env in service["env"]):
                    record(service, "config", file, line_no)
                if any(re.search(r"(?<![\w.-])(?:[\w-]+\.)*" + re.escape(domain) + r"(?![\w.-])", line) for domain in service["domains"]):
                    record(service, "domain", file, line_no)
    for finding in findings.values():
        if finding["status"] != "active_call":
            kinds = {e["kind"] for e in finding["evidence"]}
            finding["status"] = "declared_but_unused" if kinds == {"dependency"} else "signal_only"
            finding["data_types"] = [UNKNOWN]
        finding["evidence"].sort(key=lambda e: (e["kind"] not in {"sdk_call", "http_call"}, e["file"], e["line"]))
    digest = hashlib.sha256(json.dumps({"sources": sources, "catalog": catalog}, sort_keys=True).encode()).hexdigest()[:16]
    return {
        "scan_id": digest, "root": str(root), "elapsed_seconds": round(time.perf_counter() - started, 6),
        "files_scanned": len(sources), "findings": sorted(findings.values(), key=lambda f: f["service"]),
        "warnings": warnings, "limitations": LIMITATIONS, "sources": sources,
        "confidence_note": "High = recognized call and name-based data clues, not certainty about runtime flow or classification.",
        "support": "Python known SDK methods and literal HTTP calls; other languages: signals only",
    }


def get_evidence(scan, service, file, line):
    finding = next((f for f in scan["findings"] if f["service"].casefold() == service.casefold()), None)
    if not finding or not any(e["file"] == file and e["line"] == line for e in finding["evidence"]):
        raise ValueError("Evidence must match a service/file/line returned by this scan.")
    evidence = next(e for e in finding["evidence"] if e["file"] == file and e["line"] == line)
    lines = scan["sources"][file].splitlines()
    start, end = max(1, line - 2), min(len(lines), max(line + 3, evidence["end_line"]))
    return {"scan_id": scan["scan_id"], "service": service, "file": file, "line": line,
            "start_line": start, "snippet": "\n".join(lines[start - 1:end]),
            "lines": [{"line": i, "text": lines[i - 1], "highlight": i == line} for i in range(start, end + 1)]}
