---
title: Plan checkpoint summary prompt
---

<div align="center">

**English** | [中文](plan-summarize-prompt.zh-CN.md)

</div>

# Plan checkpoint summary prompt

Use this prompt at checkpoint 2 (`plan_checkpoint`), after the plan is written and before execution.

## Inputs

- The Issue and the approved Spec
- The plan

## Produce

Generate a markdown summary and save it to `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_2.md`. The supervisor takes `<supervisor-session-id>` from the current session; if it is not in context and the host does not expose a session id, use `supervisor-<YYYYMMDD-HHMMSS>`.

The summary is for the Issue sync only, for community readers with no background in the repo; compaction recovery uses `handoff.md`, so do not put local paths in the summary.

**The summary is for the Issue author to read, so it must be written in the same language as the Issue text**; for example, if the Issue is in Chinese, the summary must also be in Chinese.

```markdown
### Spec

<!--
A one-line recap; do not restate the full Spec.
-->

### Plan

<!--
Task/phase count, key deliverables, and the execution method.
-->

### Root cause

<!--
Root cause analysis. Only for bug report issues: include the bug trigger conditions, the trigger path, and the fix approach. Plain language, for readers with no background in the repo. Omit if the issue is not a bug report.
-->

### Risks

<!--
Plan-level trade-offs or open decisions; state how they were resolved. Omit if none.
-->

### Decisions

<!--
Key decisions and their basis (Issue/codebase/Spec/plan). Omit if none.
-->

### Next

Execution.

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## Do not

- Do not paste the plan or Spec full text, task briefs, or transcripts.
- Do not include local absolute paths (spec, plan, handoff) or internal pipeline details.
- Do not include secrets or credentials.
- The supervisor uploads the summary through `scripts/upload_messages`; do not upload it any other way.

## Upload

The supervisor runs the command below, adding `--type gitea` when the Issue URL is on Gitea; the default is GitHub.

```bash
scripts/upload_messages --event plan_done --issue <issue-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_2.md
```
