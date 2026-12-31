---
title: Harness adapters
---

<div align="center">

**English** | [中文](harness-adapters.zh-CN.md)

</div>

# Harness adapters

Part of the `auto-fix-git-issue-grill` skill.

Maps this skill's host-neutral operations to concrete tools on supported harnesses.

## Required `mattpocock/skills` skills

- `grilling` (model-invocable)
- `domain-modeling` (model-invocable)
- `to-spec` (`disable-model-invocation: true` — load explicitly inside this pipeline)
- `to-tickets` (`disable-model-invocation: true` — load explicitly inside this pipeline)
- `implement-spec` (`disable-model-invocation: true` — load explicitly inside this pipeline)
- `tdd` (model-invocable)
- `code-review` (model-invocable)
- `pr` (model-invocable)

`grill-with-docs` is a thin wrapper (`disable-model-invocation: true`) that invokes `grilling` and `domain-modeling`. Calling `grilling` and `domain-modeling` directly avoids model-invocation blocks while keeping the same behavior.

## Adapter table

| Concern | Hermes Agent | Google Antigravity |
|---|---|---|
| Check whether `mattpocock-skills` is available | Check installed skills/plugins for the 8 required skills (`hermes plugins list` or skill index) | Check the active session skill list or installed plugins for `mattpocock-skills` and the 8 required skills |
| Install `mattpocock-skills` if missing | Guide the user to install `https://github.com/mattpocock/skills` into Hermes skills/plugins | Guide the user to install or enable `mattpocock-skills` in Antigravity Customizations / Marketplace; do not run `hermes` CLI commands |
| Load a skill (including `disable-model-invocation: true`) | `skill_view("<skill-name>")` (or read its installed `SKILL.md` path if hidden from the index) | Read the skill's installed `SKILL.md` path directly (never copy, patch, or vendor its files) |
| Subagent dispatch for `implement-spec` | `delegate_task` (`goal`, `context`); pass `<worktree>` explicitly and keep `delegation.worktree_isolation: false` when managing ticket worktrees via `git worktree add` | `invoke_subagent` (`TypeName: "self"`, `Role`, `Prompt`, `Workspace: "inherit"`) with explicit `<worktree>` and ticket paths in `Prompt` |
| Terminal cwd behavior | Persistent across calls; pass `workdir=` or explicit `cd <worktree>` | New shell session per `run_command` call; always prefix commands with `cd <worktree> && ...` or pass `-C <worktree>` |
| Blocking rule | Only a `delegate_task` child may run repeated polling or `sleep N` | Only an `invoke_subagent` child may run repeated polling or `sleep N`; wait for reactive wakeup instead of polling |
| Escalate to human | `clarify` | `ask_question` |
