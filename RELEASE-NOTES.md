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
- `auto-fix-git-issue` now forbids the supervisor from running long-blocking tasks so child results are delivered promptly: repeated actions to confirm a condition (repeated polling, repeated `cat`) and any single action containing `sleep N` (e.g. `cd ... && sleep N ...`) may only run in a `delegate_task` child, with `sleep N` between a child's repeats. The delegation guide's per-dispatch stop section is removed; the Hermes plugin still injects the rule at the dispatch result so it survives a long context.
- `auto-fix-git-issue` checkpoint summaries now match the Issue's language: the three summary prompts state that the Issue author is the reader, so an English summary under a Chinese Issue is ruled out.
- `auto-fix-git-issue` now syncs checkpoints and Rulings to Gitea as well as GitHub: `scripts/upload_messages` takes `--type github|gitea` and posts through `gh` (the default) or `gt`; the checkpoint prompts and the message sync guide say when to pass `--type gitea`, and the secret blocker now recognizes `gitea_pat_` tokens.
- Added the `using-container` skill: run project operations (tests, builds, package changes) inside a podman container when concurrent sessions could conflict; installs podman into `$HOME/.local` from a static release when missing and keeps image storage under `$HOME` via a user `storage.conf`. ADR 0001 records why docker, distro packages, and stopping for the human were rejected.
- Added the `using-attached-locals` skill: when a prompt names one or more `attached_local_*` remote environments (the `attached_local_*` name is the `connection-id`, starting with `attached_local_` and ending with `_babecafe`; other formats are illegal ids), locate the non-empty group of MCP methods containing each `connection-id` and execute the method that fits the task.
- The `using-attached-locals` skill now treats the `attached_local_*` name as a `connection-id` rather than the environment's name: several `connection-id`s reach the same environment, and a reconnect gets a new one.
- The `using-attached-locals` skill now handles connection interruptions: when a `connection-id`'s MCP methods stop working the connection is interrupted, so continue the task by other means, and report to the human if it cannot continue.
- Added the root `GLOSSARY.md` bilingual pair with the domain's five terms: `attached-local target`, `attached-locals`, `remote environment`, `connection-id`, and `MCP method`.
- Added the `using-browser-desktop` skill: run every browser task (visiting URLs, opening pages, clicking, filling forms, logging in, reading rendered pages) by driving the one shared browser desktop's Chrome through its in-process receptionist (prefer the `browser_exec` tool), so the user watches live in the browser-desktop panel; never launch a Chrome yourself or substitute your own Selenium/Playwright automation.
- Added native Antigravity plugin packaging (`.antigravity-plugin/plugin.json`, no root `plugin.json`/`plugin.yaml`, no `hooks.json` in v1) with offline contract tests (`tests/antigravity/test_plugin.py`), extended `scripts/bump-version.py` to support JSON top-level `"version"` string fields, and neutralized `auto-fix-git-issue` skill docs with a bilingual Hermes/Antigravity adapter guide (`skills/auto-fix-git-issue/references/harness-adapters.md`).
- Hardened `auto-fix-git-issue`'s worktree contract against upstream `superpowers:using-git-worktrees` and harness `workspace` semantics: `isolated-worktree` now overrides reusing an unrelated linked worktree, forbids native worktree tools in favor of `git worktree add` under `.worktrees/` (avoiding `.gitignore` commits on the main checkout), and normalizes `GIT_DIR`/`GIT_COMMON` with a submodule guard (`--show-superproject-working-tree`); dispatch context renames `workspace` to `worktree` (`subagent-dispatch` + `isolated-worktree`) to avoid colliding with harness session workspaces and SDD workspaces; and `harness-adapters` adds a `Subagent workspace mode` row requiring `delegation.worktree_isolation: false` in Hermes's `config.yaml` and `Workspace: "inherit"` on Antigravity.
- Added the `auto-fix-git-issue-grill` skill: an unattended Issue-to-PR pipeline built on `mattpocock/skills` (`grilling`, `domain-modeling`, `to-spec`, `to-tickets`, `implement-spec`, `tdd`, `code-review`, `pr`) in local file mode (`<worktree>/.scratch/<slug>/`), with inline `git worktree add` isolation, PR delivery, and optional `scripts/upload_messages` sync.

## v0.1.0 (2026-11-20)

Initial wiserkit release.

- Added the `auto-fix-git-issue` skill: Issue → readiness gate → spec → plan → superpowers SDD delivery → PR, with three checkpoint summaries synced to Issue/PR comments.
- Added native Hermes packaging: `.hermes-plugin/plugin.yaml` plus `__init__.py`, which registers bundled skills and injects a compact first-turn skill hint.
- Added bilingual documentation (English + `.zh-CN.md` twins) with `*.i18n.yaml` hash records and a pairing checker.
- Added project scaffolding: MIT license, agent/contributor guidelines, docs, GitHub templates, and version bump tooling.
- Added offline test gates for skill layout and size, `upload_messages` with a fake `gh`, Hermes registration/bootstrap, shell lint, and version bumping; unified under `tests/run-all.sh`.
