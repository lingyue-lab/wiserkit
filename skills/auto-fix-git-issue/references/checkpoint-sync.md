---
title: Checkpoint sync
---

<div align="center">

**English** | [中文](checkpoint-sync.zh-CN.md)

</div>

# Checkpoint sync

Part of the `auto-fix-git-issue` skill.

Defines the three checkpoint summaries, the Rulings upload path, and the final review summary. Checkpoint 3's Delivery Summary includes the SDD final whole-branch review.

## Checkpoints

Three checkpoints: after brainstorming (checkpoint 1), after the plan (checkpoint 2), and after execution creates the PR (checkpoint 3). Each checkpoint generates its summary with the matching prompt template and calls `scripts/upload_messages` with the command in that prompt's Upload section to post it as an Issue/PR comment.

| # | Checkpoint | When | Prompt template |
|---|------------|------|-----------------|
| 1 | brainstorming_checkpoint | After the Spec is approved | [brainstorming-summarize-prompt.md](../brainstorming-summarize-prompt.md) |
| 2 | plan_checkpoint | After the plan is approved | [plan-summarize-prompt.md](../plan-summarize-prompt.md) |
| 3 | whole_checkpoint | After finishing creates the PR | [whole-summarize-prompt.md](../whole-summarize-prompt.md) |

Command and prompt paths are relative to this skill directory; `cd` there first or use absolute paths. Checkpoint 3 posts one Delivery Summary (`whole_done`); the final review summary is part of it.

## Rulings

Upload every approval, denial, and forwarded human answer as `Ruling: <what you decided> — <why>` through the same entry point:

```bash
scripts/upload_messages --event triage --issue <issue-url> "Ruling: ... — ..."
```

For a Gitea Issue, add `--type gitea` to the command; the default is GitHub (`--type github`).

## Failure handling

`scripts/upload_messages` posts to GitHub Issues/PRs through `gh` (the default) and to Gitea Issues/PRs through `gt` (`--type gitea`); treat other Issue systems as "not synced". If there is no Issue URL, the selected CLI (`gh` or `gt`) is unavailable, or an upload fails, treat that upload as "not synced" and continue; if finishing therefore cannot create the PR (tests fail, repo rules require human review first, or another reason), stop before checkpoint 3, report to the human, and wait for their decision; do not upload the checkpoint 3 Delivery Summary.

On failure, report only the script's error; do not print the pending content, retry, or split long text.

## Final review

Checkpoint 3's Delivery Summary includes the SDD final whole-branch review. The visible part is a structured summary:

- the reviewer's verdict (Ready to merge? Yes / No / With fixes) and the scoped re-review outcome;
- a findings table with `Severity | Finding (file:line) | Resolution | Re-review`, where Resolution is fixed in the fix wave / deferred / residual with ruling and Re-review is ADDRESSED / NOT ADDRESSED / clean / no fix wave;
- the disclaimer: "Automated final review history; the PR diff is the source of truth. Residual findings need human judgment."

The visible summary stays within the 150–300 word target; Minor items can be grouped under Deferred minors. If the review found no findings, write `No findings; ready to merge.` instead of the table.

An optional collapsed `<details>` appendix may carry the reviewer report and the scoped re-review report verbatim, after redacting local absolute paths, session/delegation identifiers, and secrets. The appendix is outside the visible summary's word target. In the Delivery Summary it is raw HTML; do not wrap it in a code fence, and keep the blank lines around the inner Markdown.

The final review happens inside SDD before finishing creates the PR. If its result is unavailable at checkpoint 3 (self-review fallback, or lost after compaction), say so in the Delivery Summary; do not reconstruct it from a summary.
