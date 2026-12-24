# Report template

Use this structure for every audit. Keep sections in this order and do not add a section
that is empty of evidence.

```markdown
# n8n Workflow Audit — <workflow name>
Date: <YYYY-MM-DD>
Export: <file name> · <node count> nodes · <active or inactive>
Scope: static review of one export + manual pass on AI tools, approval gates, test coverage
Not verified: runtime logs, instance configuration, provider-side credential scopes

## Verdict
<2–3 sentences: would this survive a bad week unattended? What breaks first?>
Counts: <n> findings — <x> HIGH / <y> MED / <z> LOW

## Findings (ranked)
| # | Severity | Node | Finding | Fix (one line) |

## Detail
### [HIGH] <title>
- Node: `<node name>`
- Evidence: <the field, value or pattern that was found>
- Why it matters: <what happens in production>
- Fix: <exact parameter / node change>

(repeat for each finding, ranked HIGH → MED → LOW)

## What breaks first
<One paragraph: the most likely failure and how the client would find out.>

## Free first step
<One sentence: the single fix that can be done in minutes.>

## Limits of this review
<What a static export cannot show.>
```
