# n8n workflow audit — the ten checks

Each check lists what to look at in the export, what counts as a pass, and the severity when it fails.

| # | Check | Where to look | Passes when | Fail severity |
|---|---|---|---|---|
| 1 | Trigger security | webhook node `parameters.authentication`; signature check after it | Auth is Header/Basic/n8n credential, or an HMAC check fails closed | HIGH if `none` |
| 2 | Credentials | every node's `credentials`; all string parameters | No secret in parameters; named credentials attached; least scope | HIGH for a hardcoded secret; MED for declared auth with no credential |
| 3 | Failure paths | `settings.errorWorkflow`; `retryOnFail`; `onError` | Error workflow attached; retries with backoff on HTTP; no silent continue on write/send nodes | HIGH if no error workflow; MED otherwise |
| 4 | Idempotency | code and HTTP nodes before a write | Upsert key, dedupe set, or run id makes a repeated delivery harmless | MED |
| 5 | Concurrency & limits | schedule/webhook triggers; queue mode; rate limit settings | Concurrency bounded; third-party rate limits respected; no overlapping cron | MED |
| 6 | AI-node safety | `@n8n/n8n-nodes-langchain.agent`; tools; output parser; model params | Tools allowlisted; structured output parser on; spend/rate cap; human approval before side effects | MED (HIGH if untrusted input reaches a tool) |
| 7 | Data hygiene | `settings.saveDataSuccessExecution`, `saveExecutionProgress`; field names | Retention set; no PII/tokens in execution history or logs | LOW–MED |
| 8 | Change safety | versions pinned; Git; staging vs prod | Workflow in version control; node versions pinned; a way to test before prod | MED |
| 9 | Test coverage | three failure scenarios | Each scenario was replayed: timeout, bad input, duplicate delivery | MED |
| 10 | Handover | README / runbook in the repo or workflow notes | Owner named; rollback step; what to check when it breaks | LOW–MED |

## What a static checker cannot see

- Whether tools exposed to the AI agent are actually limited to what the task needs.
- Whether credentials have least-privilege scope in the provider.
- Runtime logs, queue mode configuration, instance-level retention settings.
- Human approval gates (whether someone really looks before the send/write).

Say this explicitly in the report instead of implying it was checked.
