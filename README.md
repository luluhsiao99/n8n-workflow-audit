# n8n Workflow Hardening Audit

**Demo passes. Production is where n8n workflows break quietly.**

A small, repeatable production-readiness review for n8n workflows: ten checks, ranked
fixes, and a handover you keep. This repo is the public toolkit behind the audit — a
**skill** (`SKILL.md`) plus a **zero-dependency Python checker** that reads an exported
workflow JSON and produces a ranked finding table.

**See a real sample report:** [`docs/sample-report.md`](docs/sample-report.md) — the checker's full
output on the bundled deliberately-flawed example (12 findings: 4 high / 6 medium / 2 low).

## Quick start

```bash
# 1. Export the workflow from n8n: open workflow -> menu -> Download
# 2. Run the static checks
python scripts/audit_workflow.py path/to/workflow.json

# machine-readable
python scripts/audit_workflow.py path/to/workflow.json --json
```

Sample output on the bundled flawed example (`examples/sample_workflow.json`):

```
**Findings:** 12 total — 4 high / 6 medium / 2 low
| # | Severity | Check | Node | Finding |
| 1 | HIGH | trigger-security | `Quote Webhook` | Public webhook accepts unauthenticated requests |
| 2 | HIGH | code-safety | `Parse Request` | Code node: eval() |
| 3 | HIGH | failure-paths | `(workflow)` | No error workflow configured |
```

## What it checks

| # | Check | Example failure |
|---|---|---|
| 1 | Trigger security | webhook with `authentication: none` |
| 2 | Credentials | key pasted into a node parameter |
| 3 | Failure paths | no error workflow; HTTP node without retry; continue-on-fail on a write |
| 4 | Idempotency | (manual) repeated delivery writes twice |
| 5 | Concurrency & limits | (manual) unbounded or overlapping runs |
| 6 | AI-node safety | agent without structured output; unchecked tools |
| 7 | Data hygiene | full payloads kept in execution history |
| 8 | Change safety | (manual) no Git, no staging |
| 9 | Test coverage | (manual) no replayed failure scenarios |
| 10 | Handover | (manual) no runbook |

Static checks cover 1, 2, 3, 6, 7 and parts of 2; items 4, 5, 8, 9, 10 are marked
`manual` in `references/checklist.md`.

## The audit as a service

The same checks are offered as a fixed-fee review of one workflow you already run:
ranked issue register, fix pack, a walkthrough, and a re-check. Scope, current price
and turnaround are stated on the one-page brief. The brief is the single source of
truth and is updated in place, so these links stay valid.

- Service home (bilingual overview): <https://luluhsiao99.github.io/n8n-workflow-audit/> — the full page; the one-page briefs below are the short version.
- One-page brief (online): [中文版](https://luluhsiao99.github.io/n8n-workflow-audit/one-pager.html) · [English](https://luluhsiao99.github.io/n8n-workflow-audit/one-pager-en.html) — source: [`docs/one-pager.html`](docs/one-pager.html), [`docs/one-pager-en.html`](docs/one-pager-en.html).
- Earlier layout, kept for the record: [`docs/one-pager-en-zh.html`](docs/one-pager-en-zh.html), [`docs/one-pager.pdf`](docs/one-pager.pdf), [`docs/one-pager-en-zh.pdf`](docs/one-pager-en-zh.pdf) — archived; its wording differs from the current brief.
- Free sample: send one workflow export (credentials removed) and get a short red-flag list back.
- v0.3 (2026-12-29): added one more check — **Configured ≠ Effective at Runtime** (配好了 ≠ 运行时生效): a runtime-evidence review for check 06 and the four “needs your confirmation” items, reported on a dedicated page. Links and pricing unchanged; earlier layout kept in `backups/v2026-12-25/`.
- Hire / questions: [luluhsiao99@gmail.com](mailto:luluhsiao99@gmail.com) · GitHub issues on this repo.

## Who is behind this

LuLu Hsiao — 20+ years in process design and internal controls (IPO control cycles, approval
matrices, segregation of duties), 12 ERP/MES implementations across 9 industries, now
building AI-agent pipelines and guardrail-first tooling. One-person company (OPC):
you talk to the person who does the work.

In plain words: in the automation workflows you built with AI, I find the weak spots —
the places that quietly waste credits and time — and fix them.

## Evidence, and what it is not

The methods in this repo come from work shipped for AI-agent and data-pipeline contests.
Those numbers are real runs, and they are **local runs with logs**, not CI badges:

- **BlackBox** — audit-first guardrails for AI agents with a one-action kill switch.
  `pytest`: 37 passed. Trap Pack: 22 adversarial cases — 15 blocked by a guardrail,
  5 held and flagged, 2 held only.
- **inputguard** — fail-loud input validation for LLM pipelines. 124 tests passed;
  12/12 trap-pack cases; independent verification report.
- **Bytex** — .NET trading toolkit. `dotnet build` 0 warnings / 0 errors; EMA backtest
  5,000 iterations; 72 passing read-only live checks across 8 venues / 17 contract
  families with no API key.

**Not claimed:** the source repos' GitHub Actions have 0 runs — those suites were
executed from a local checkout (pytest, node --test, dotnet test/backtest). The evidence
is the runner output and logs, not a green check mark on GitHub. If you need a run
reproduced on your machine or in your CI, say so and it will be run there.

## Repo layout

```
SKILL.md                      Skill definition (when to use, procedure, severity)
references/checklist.md       The ten checks, pass/fail criteria
references/report-template.md Report skeleton
scripts/audit_workflow.py     Static checker (Python 3, stdlib only)
examples/sample_workflow.json Deliberately flawed sample
docs/index.html               Landing page (中文 / English)
docs/one-pager.html           Service one-page brief (中文)
docs/one-pager-en.html        Service one-page brief (English)
docs/one-pager-en-zh.html     Bilingual earlier layout, archived (banner on page)
docs/one-pager.pdf            Archived earlier layout, PDF (中文)
docs/one-pager-en-zh.pdf      Archived earlier layout, PDF (bilingual)
docs/sample-report.md         Full checker output on the flawed sample
```

## Limits

A static export cannot show runtime logs, instance configuration, queue mode, or
provider-side credential scopes. The report says what was not verified instead of
implying it was checked.

## License

MIT
