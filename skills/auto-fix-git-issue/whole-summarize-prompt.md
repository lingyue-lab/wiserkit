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
- The SDD finish summary (including Rulings; the SDD ledger stays at `<worktree>/.superpowers/sdd/<plan>/`)
- The final whole-branch review result and the scoped re-review result, if a fix wave ran
- The PR created by the finish step

If the final review result is unavailable (self-review fallback, or lost after compaction), say so in the Final review section; do not reconstruct it from a summary.

## Produce

Generate a markdown summary and save it to `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md`. The supervisor takes `<supervisor-session-id>` from the current session; if it is not in context and the host does not expose a session id, use `supervisor-<YYYYMMDD-HHMMSS>`.

The optional `<details>` appendix is raw HTML in the final summary; do not wrap it in a code fence. Keep the blank lines around the inner Markdown so GitHub renders it as a collapsible section.

When pasting the two reports, demote any headings inside them so they sit below the `###` section headings; otherwise keep the text verbatim after redaction.

**The summary is for the Issue author to read, so it must be written in the same language as the Issue text**; for example, if the Issue is in Chinese, the summary must also be in Chinese.

```markdown
### Delivered

<!--
What changed, grouped by area.
-->

### Tests

<!--
Commands run and a pass/fail summary. Omit if none.
-->

### Final review

<!--
The reviewer's verdict (Ready to merge? Yes / No / With fixes) and the scoped re-review outcome. Add one row per finding at Critical/Important/Minor with its file:line and disposition: fixed in the fix wave, deferred, or residual with ruling. Group Minor items into Deferred minors when they are not individually actionable. If the review found no findings, write "No findings; ready to merge." instead of the table. If the review result was unavailable, say so.
-->

| Severity | Finding (file:line) | Resolution | Re-review |
|---|---|---|---|
| <Severity> | <one-line finding, `path:line`> | <fixed in fix wave / deferred / residual with ruling> | <ADDRESSED / NOT ADDRESSED / clean / no fix wave> |

> Automated final review history; the PR diff is the source of truth. Residual findings need human judgment.

<!--
Optional: include the original reports in a collapsed appendix for reviewers who want them, or delete this block. Redact local absolute paths, session/delegation identifiers, and secrets. The appendix is outside the visible summary's word target.
-->

<details>
<summary>Final review details</summary>

### Reviewer report

<!-- Paste the reviewer report here, verbatim after redaction. -->

### Scoped re-review

<!-- Paste the scoped re-review report here, verbatim after redaction; omit this section if no fix wave ran. -->

</details>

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

<!--Target 150–300 words for the visible summary. Hard cap 1,000 words. The optional <details> appendix is outside this target; keep it limited to the two reports. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## Do not

- Do not paste full test logs, diffs, the SDD ledger, or transcripts.
- Do not include local absolute paths (worktree, ledger) or internal pipeline details in the summary or the appendix.
- Do not include secrets or credentials.
- Do not paste the full reviewer report in the visible summary; it may appear only in the optional collapsed `<details>` appendix, after redacting local absolute paths, session/delegation identifiers, and secrets.
- The supervisor uploads the summary through `scripts/upload_messages`; do not upload it any other way.

## Upload

The supervisor runs the command below, adding `--type gitea` when the PR URL is on Gitea; the default is GitHub.

```bash
scripts/upload_messages --event whole_done --pr <pr-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md
```
