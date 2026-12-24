#!/usr/bin/env python3
"""Static production-readiness audit for an exported n8n workflow (JSON).

Usage:
    python audit_workflow.py path/to/workflow.json            # markdown report
    python audit_workflow.py path/to/workflow.json --json     # machine-readable

No network, no credentials, no execution. Pure inspection of the export.
"""

import json
import re
import sys
from collections import Counter

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
SEVERITY_LABEL = {"high": "HIGH", "medium": "MED", "low": "LOW"}

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_\-]{16,}", "OpenAI-style key"),
    (r"ghp_[A-Za-z0-9]{20,}", "GitHub personal access token"),
    (r"github_pat_[A-Za-z0-9_]{20,}", "GitHub fine-grained token"),
    (r"xox[baprs]-[A-Za-z0-9\-]{10,}", "Slack token"),
    (r"AKIA[0-9A-Z]{16}", "AWS access key id"),
    (r"Bearer\s+[A-Za-z0-9._\-]{16,}", "Bearer token"),
    (r"(?i)(api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{10,}", "key/secret assigned in text"),
]

CODE_RISKS = [
    (r"\beval\s*\(", "eval()", "high"),
    (r"new\s+Function\s*\(", "new Function()", "high"),
    (r"\bchild_process\b|\brequire\s*\(", "require()/child_process module access", "high"),
    (r"\$env\b|process\.env", "environment variable access from Code node", "medium"),
    (r"\$execution\.execution\.resumeUrl|\$execution\.id", "execution metadata interpolation", "low"),
    (r"fetch\s*\(\s*\$\w+", "fetch() with a dynamic (untrusted) URL", "high"),
]


def add(findings, severity, check, node, title, detail, fix):
    findings.append({
        "severity": severity,
        "check": check,
        "node": node or "(workflow)",
        "title": title,
        "detail": detail,
        "fix": fix,
    })


def walk_strings(obj):
    """Yield every string in a nested structure."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)


def audit(wf):
    findings = []
    nodes = wf.get("nodes") or []
    settings = wf.get("settings") or {}

    if not isinstance(nodes, list):
        raise SystemExit("Not an n8n export: 'nodes' is not a list.")

    # --- Webhook / trigger exposure -------------------------------------
    for n in nodes:
        ntype = (n.get("type") or "").lower()
        name = n.get("name") or "unnamed"
        params = n.get("parameters") or {}

        if ntype.endswith("webhook"):
            auth = params.get("authentication")
            if auth in (None, "", "none", "none "):
                add(findings, "high", "trigger-security", name,
                    "Public webhook accepts unauthenticated requests",
                    "This webhook has no Header Auth / Basic Auth / n8n credential configured. "
                    "Anyone who discovers the URL can post arbitrary JSON into the workflow.",
                    "Enable Header Auth or Basic Auth on the webhook node, or verify an HMAC "
                    "signature in the next node and fail closed.")

        # --- Node-level error behaviour --------------------------------
        on_error = n.get("onError") or n.get("continueOnFail")
        if on_error in (True, "continueRegularOutput"):
            add(findings, "medium", "failure-paths", name,
                "Node continues after failure",
                "onError=continueRegularOutput keeps the run 'green' while this node fails; "
                "downstream nodes silently process empty or partial data.",
                "Set onError to 'stopWorkflow' on write/send nodes, or use continueErrorOutput "
                "and route the error branch to an alert.")

        if ntype.endswith("httprequest"):
            if not n.get("retryOnFail"):
                add(findings, "medium", "failure-paths", name,
                    "HTTP node has no retry",
                    "A single timeout or 5xx from the remote API fails the node outright.",
                    "Enable 'Retry On Fail' with 3 tries and ~2s backoff; send persistent "
                    "failures to the error workflow.")
            auth = params.get("authentication")
            if auth not in (None, "", "none", "none ") and not (n.get("credentials") or {}):
                add(findings, "medium", "credentials", name,
                    "HTTP node declares auth but has no credential attached",
                    f"parameters.authentication = {auth!r}, yet 'credentials' is empty. "
                    "The node fails at runtime (or the key was pasted inline).",
                    "Attach a named n8n credential and keep the secret out of parameters.")
            url = params.get("url")
            if isinstance(url, str) and ("{{" in url and "$json" in url):
                add(findings, "medium", "data-boundary", name,
                    "HTTP URL is built from upstream data (SSRF / injection risk)",
                    "The request URL includes an expression over $json. If the JSON comes from "
                    "untrusted input (email, webhook, form), the caller controls the destination.",
                    "Allowlist hosts, or validate the URL against a fixed domain before the request.")

        # --- AI agent nodes --------------------------------------------
        if "langchain.agent" in ntype:
            if not params.get("hasOutputParser"):
                add(findings, "medium", "ai-safety", name,
                    "AI agent has no structured output parser",
                    "Free-text output goes downstream unchecked; a prompt-injected instruction "
                    "can change the shape of what is written to CRM/DB.",
                    "Enable 'Structured Output Parser' with a schema, and validate fields "
                    "before any write node.")
            add(findings, "low", "ai-safety", name,
                "AI agent present: confirm guardrails manually",
                "Static checks cannot see tool allowlists, spend caps, or approval gates.",
                "Confirm: tools limited to what the workflow needs; model spend/rate cap; "
                "human approval before external side effects (send, post, write).")

        # --- Code node --------------------------------------------------
        if ntype.endswith(".code"):
            code = params.get("jsCode") or params.get("pythonCode") or ""
            if isinstance(code, str):
                for pattern, label, sev in CODE_RISKS:
                    if re.search(pattern, code):
                        add(findings, sev, "code-safety", name,
                            f"Code node: {label}",
                            "The code in this node matches a risky pattern. Code nodes run in "
                            "the n8n process with access to workflow data.",
                            "Avoid dynamic code execution and env access; pass inputs explicitly "
                            "and use HTTP Request nodes for outbound calls.")

    # --- Workflow settings ---------------------------------------------
    if not settings.get("errorWorkflow"):
        add(findings, "high", "failure-paths", "(workflow)",
            "No error workflow configured",
            "When a run fails, nobody is notified unless a separate error workflow is set "
            "in Workflow Settings.",
            "Create a tiny error workflow (Error Trigger -> Slack/Email/Heartbeat) and attach "
            "it here.")

    if settings.get("saveDataSuccessExecution") == "all" and settings.get("saveExecutionProgress"):
        add(findings, "low", "data-hygiene", "(workflow)",
            "Full execution payloads are retained",
            "Successful runs keep all data and progress. If payloads contain PII or tokens, "
            "they live in the execution history until pruned.",
            "Set a retention policy (prune older executions) or switch success saves to "
            "'saveDataSuccessExecution: none' where debugging does not need it.")

    # --- Hardcoded secrets anywhere in the export ------------------------
    for n in nodes:
        name = n.get("name") or "unnamed"
        for s in walk_strings(n):
            for pattern, label in SECRET_PATTERNS:
                m = re.search(pattern, s)
                if m:
                    add(findings, "high", "credentials", name,
                        f"Possible hardcoded secret ({label})",
                        f"Matched text fragment: {m.group(0)[:12]}... in a node parameter.",
                        "Move it to a named credential or environment variable referenced "
                        "through a credential, and rotate the key.")

    # De-duplicate findings on (check, node, title)
    seen = set()
    out = []
    for f in findings:
        key = (f["check"], f["node"], f["title"])
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    out.sort(key=lambda f: SEVERITY_RANK[f["severity"]])
    return out


def render_md(wf, findings):
    name = wf.get("name") or "(untitled workflow)"
    counts = Counter(f["severity"] for f in findings)
    lines = []
    lines.append(f"# n8n workflow audit — {name}")
    lines.append("")
    lines.append(f"**Findings:** {len(findings)} total — "
                 f"{counts.get('high', 0)} high / {counts.get('medium', 0)} medium / {counts.get('low', 0)} low")
    lines.append("")
    lines.append("| # | Severity | Check | Node | Finding |")
    lines.append("|---|---|---|---|---|")
    for i, f in enumerate(findings, 1):
        lines.append(f"| {i} | {SEVERITY_LABEL[f['severity']]} | {f['check']} | `{f['node']}` | {f['title']} |")
    lines.append("")
    for i, f in enumerate(findings, 1):
        lines.append(f"## {i}. [{SEVERITY_LABEL[f['severity']]}] {f['title']}")
        lines.append(f"- **Node:** `{f['node']}`")
        lines.append(f"- **Why it matters:** {f['detail']}")
        lines.append(f"- **Fix:** {f['fix']}")
        lines.append("")
    if not findings:
        lines.append("No findings from the static checks. Manual review still recommended for ")
        lines.append("AI-node tool permissions, spend caps and human-approval gates.")
    return "\n".join(lines)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if not args:
        print(__doc__.strip())
        raise SystemExit(2)
    with open(args[0], "r", encoding="utf-8") as fh:
        wf = json.load(fh)
    findings = audit(wf)
    if as_json:
        print(json.dumps({"workflow": wf.get("name"), "findings": findings}, ensure_ascii=False, indent=2))
    else:
        print(render_md(wf, findings))


if __name__ == "__main__":
    main()
