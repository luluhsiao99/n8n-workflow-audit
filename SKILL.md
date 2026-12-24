---
name: n8n-workflow-audit
description: Audit an exported n8n workflow JSON for production-readiness before or after go-live. Use when the user shares an n8n workflow export (.json) and asks for a hardening review, a risk list, a fix plan, or a second opinion on an automation someone else built; also use when reviewing reliability, security or handover quality of an n8n workflow in a proposal or due-diligence context.
---

# n8n Workflow Audit

A fixed, repeatable review of one n8n workflow against ten production checks.
Output is a ranked issue register with a fix per issue — not general advice.

## Inputs

- The workflow export (`.json`, from n8n: open workflow → menu → Download).
- One sentence of context: what the workflow does, and when it last broke.
- Never ask for live credentials. If any are in the export, flag them and stop using them.

## Procedure

1. **Static pass.** Run the checker and keep its raw output:
   `python scripts/audit_workflow.py <workflow.json>`
   (Use `--json` if you need structured findings.)
2. **Manual pass.** Read the same JSON for what code cannot see:
   - Are tools on the AI Agent node limited to what the workflow actually needs?
   - Is there any human-approval gate before an external side effect (send, post, write, pay)?
   - Is there a spend / rate cap on model and API calls?
   - Do retries exist where the workflow re-sends or re-writes (idempotency key, dedupe)?
   - Is queue mode / concurrency bounded for anything with volume?
   - Could an untrusted field (email body, form answer, webhook payload) reach a tool call,
     a URL, a query, or a prompt?
3. **Merge, de-duplicate, rank.** Every finding gets: severity, check, node, why it matters,
   the fix. Use `references/report-template.md` exactly.
4. **State the boundary.** Say what was not verifiable from a JSON export (runtime logs,
   instance config, credential scopes) instead of implying it was checked.

## Severity

- **HIGH** — silent data loss, unauthenticated entry point, secret exposure, or an
  unreviewed write from an AI-controlled step.
- **MED** — a failure that will happen eventually and be noticed late: no retry, no
  error workflow, missing schema check, user-controlled URL.
- **LOW** — hygiene and handover: retention policy, naming, undocumented assumptions.

## Rules

- One finding = one fix. Do not pad the report with generic best practice.
- Do not claim a runtime behaviour that the JSON cannot show.
- Keep the tone of an auditor: evidence first, then the instruction.
- See `references/checklist.md` for the ten checks and pass/fail criteria.
