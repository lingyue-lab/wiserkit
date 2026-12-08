---
title: Brainstorming checkpoint summary prompt
---

<div align="center">

**English** | [中文](brainstorming-summarize-prompt.zh-CN.md)

</div>

# Brainstorming checkpoint summary prompt

Use this prompt at checkpoint 1 (`brainstorming_checkpoint`), after the `superpowers:brainstorming` subagent has finished the approved Spec and before dispatching `superpowers:writing-plans`.

## Inputs

- The Issue (title, body, comments)
- The approved Spec (file path)
- The builder-check findings and the supervisor's triage
- The supervisor's rulings so far

## Produce

Generate a markdown summary and save it to `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_1.md`. The supervisor takes `<supervisor-session-id>` from the current session; if it is not in context and the host does not expose a session id, use `supervisor-<YYYYMMDD-HHMMSS>`.

The summary is for the Issue sync only, for community readers with no background in the repo; compaction recovery uses `handoff.md`, so do not put local paths in the summary.

**The summary is for the Issue author to read, so it must be written in the same language as the Issue text**; for example, if the Issue is in Chinese, the summary must also be in Chinese.

```markdown
### Issue

<!--
Number and a one-line problem statement.
-->

### Spec

<!--
The approved design in 3–6 bullets: behavior, interfaces, constraints.
-->

### Review

<!--
Material findings from the design review and how they were resolved (or "nothing important left").
-->

### Decisions

<!--
Key decisions and their basis (Issue/codebase). Omit if none.
-->

### Out of scope

<!--
What the Spec explicitly excludes.
-->

### Next

The plan dispatch.

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## Do not

- Do not paste the Spec, the full Issue text, transcripts, or diffs.
- Do not include local absolute paths (spec, plan, handoff) or internal pipeline details.
- Do not include secrets or credentials.
- The supervisor uploads the summary through `scripts/upload_messages`; do not upload it any other way.

## Upload

The supervisor runs the command below, adding `--type gitea` when the Issue URL is on Gitea; the default is GitHub.

```bash
scripts/upload_messages --event brainstorming_done --issue <issue-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_1.md
```
