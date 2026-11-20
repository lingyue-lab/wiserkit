---
title: Whole-delivery checkpoint summary prompt
---

<div align="center">

**English** | [中文](whole-summarize-prompt.zh-CN.md)

</div>

# Whole-delivery checkpoint summary prompt

Use this prompt at checkpoint 3 (`whole_checkpoint`), after SDD has finished (its finish step invokes `superpowers:finishing-a-development-branch` and creates the PR).

## Inputs

- The Issue, the approved Spec, and the plan
- `git log` / `git diff --stat` for the delivered branch
- The SDD finish summary (including Rulings; the SDD ledger is deleted at finish)
- The final review result
- The PR created by the finish step

## Produce

Generate a markdown summary and save it to `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md`. The supervisor takes `<supervisor-session-id>` from the current session; if it is not in context and the host does not expose a session id, use `supervisor-<YYYYMMDD-HHMMSS>`.

The summary is for the PR sync only, for community readers with no background in this pipeline; do not put local paths or internal pipeline details in it.

```markdown
### Delivered

<!--
What changed, grouped by area.
-->

### Tests & review

<!--
Commands run and a pass/fail summary; the review verdict.
-->

### Deferred minors

<!--
Known follow-ups, if any. Omit if none.
-->

### Decisions

<!--
Key decisions made during execution (including the finishing branch/PR choice and base branch), with a pointer to the details. Omit if none.
-->

### PR

<!--
The link.
-->

### Next

Human review.

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in this pipeline.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## Do not

- Do not paste full test logs, diffs, the SDD ledger, or transcripts.
- Do not include local absolute paths (worktree, ledger) or internal pipeline details.
- Do not include secrets or credentials.
- The supervisor uploads the summary through `scripts/upload_messages`; do not upload it any other way.

## Upload

The supervisor runs:

```bash
scripts/upload_messages --event whole_done --pr <pr-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md
```
