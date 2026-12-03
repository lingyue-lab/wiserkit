---
title: wiserkit Release Notes
---

<div align="center">

**English** | [中文](RELEASE-NOTES.zh-CN.md)

</div>

# Release Notes

## Unreleased

- Added Hermes 0.22.0–0.23.3 compatibility: plugin skills are listed natively in the system prompt's available-skills index on those versions, with descriptions clipped by `skills.index_desc_limit`.
- Added a post-compaction repair: when the bootstrap marker is gone from non-summary history (typically after a compaction summary), `pre_llm_call` re-injects the hint once per session/compaction fingerprint. Discovery now survives compaction on Hermes 0.20.5–0.21.x too; the `platform != "subagent"` guard is unchanged.
- `auto-fix-git-issue` checkpoint 3's Delivery Summary now includes the SDD final whole-branch review verdict, findings with file:line and resolution, and the scoped re-review outcome, with an optional collapsed details appendix for the original reports. There is no separate review comment or checkpoint 4: the final review runs before the PR exists.
- `auto-fix-git-issue` now mandates an isolated worktree: after the readiness gate and before brainstorming, the supervisor creates and enters one via `superpowers:using-git-worktrees` (pre-authorized, no consent question); spec, plan, and SDD all run there, and the main checkout is no longer modified. Worktree creation failure stops the pipeline for a human decision instead of falling back to in-place work.
- `auto-fix-git-issue` now retains the delivery worktree and its SDD plan workspace directory (`.superpowers/sdd/<plan>/`) for local audit; it never deletes the worktree or runs SDD's final-review `rm -rf <workspace>` cleanup, and only a human may remove them.
- `auto-fix-git-issue` now prefixes synced Issue/PR comments with YAML frontmatter (`stage: <checkpoint>`, `author: LeapAide`) instead of a hidden HTML comment.
- `auto-fix-git-issue` no longer treats the host's nested-delegation capability (`delegation.max_spawn_depth`, `delegation.orchestrator_enabled`) as a dispatch precondition: the delegation guide drops the check, its checklist entry, and the repeated fallback clause, so the supervisor no longer pauses to ask about host configuration. The builder-check review falls back to `superpowers:brainstorming`'s own behavior.
- `auto-fix-git-issue` checkpoint 2's plan summary now carries an optional `Root cause` section for bug report Issues: the bug trigger conditions, the trigger path, and the fix approach, written in plain language. It is omitted for Issues that are not bug reports.
- The three `auto-fix-git-issue` checkpoint summaries now target readers with no background in the target repository instead of readers of this pipeline: every summary stands on its own.
- `auto-fix-git-issue`'s worktree guide now records the cwd pitfall: the supervisor's terminal cwd persists between calls, and the SDD scripts resolve their output directory from it, so a stale cwd silently writes briefs and review packages outside the worktree. Pass `workdir=` per command and check the printed output path.
- `auto-fix-git-issue`'s subagent dispatch goals now state the reply contract explicitly: the child's final message is exactly the `## Kind` / `## Gate` / `## Supplement` / `## Handoff Path` template with nothing outside it, written as the reply text rather than into a file. `## Supplement` carries only decision-relevant facts the handoff does not already hold. The message template carries the same contract.
- `auto-fix-git-issue` now requires the supervisor to end its turn immediately after dispatching a background child: it must not wait, poll, tail, or read the child's `live_transcript`, because the host delivers the child's gate/report only as a new user turn when the supervisor is idle. Polling delays gate delivery to the end of the turn and lets the supervisor act on an early transcript result, bypassing the gate protocol.
- `auto-fix-git-issue` now forbids reading or polling `live_transcript` before the child's result arrives, and tells the supervisor to end the turn when it has no independent work; independent post-dispatch work is allowed, but the child's result still arrives only after the turn ends. After the result arrives, the supervisor may read the transcript for debugging.
- `auto-fix-git-issue` hardens the post-dispatch stop rule: after any background dispatch, including SDD task reviewers, the supervisor must not read `live_transcript`, `tail`, `sleep`, or call `delegate_task(action="list")` before the child's result arrives; it does unrelated work or writes a one-line stop and ends the turn. The guide explicitly overrides the host's `live_transcripts_hint` and `control_hint`, and the Hermes plugin injects a fresh stop reminder at the dispatch result so the rule survives a long context.
- `auto-fix-git-issue` checkpoint summaries now match the Issue's language: the three summary prompts state that the Issue author is the reader, so an English summary under a Chinese Issue is ruled out.

## v0.1.0 (2026-11-20)

Initial wiserkit release.

- Added the `auto-fix-git-issue` skill: Issue → readiness gate → spec → plan → superpowers SDD delivery → PR, with three checkpoint summaries synced to Issue/PR comments.
- Added native Hermes packaging: `.hermes-plugin/plugin.yaml` plus `__init__.py`, which registers bundled skills and injects a compact first-turn skill hint.
- Added bilingual documentation (English + `.zh-CN.md` twins) with `*.i18n.yaml` hash records and a pairing checker.
- Added project scaffolding: MIT license, agent/contributor guidelines, docs, GitHub templates, and version bump tooling.
- Added offline test gates for skill layout and size, `upload_messages` with a fake `gh`, Hermes registration/bootstrap, shell lint, and version bumping; unified under `tests/run-all.sh`.
