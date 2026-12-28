---
title: Harness adapters
---

<div align="center">

**English** | [中文](harness-adapters.zh-CN.md)

</div>

# Harness adapters

Part of the `auto-fix-git-issue` skill.

Maps the skill's host-neutral pipeline concepts to the concrete tools, commands, and runtime behaviors of each supported harness.

## Adapter table

| Concern | Hermes Agent | Google Antigravity |
|---|---|---|
| Check whether `superpowers` is available | Run `hermes plugins show superpowers` | Check the active session skill list for `brainstorming`, `writing-plans`, `subagent-driven-development`, `finishing-a-development-branch`, and `using-git-worktrees` (or check installed plugins in Customizations / Marketplace) |
| Install `superpowers` if missing | Run `hermes plugins install obra/superpowers --enable` | Guide the user to install or enable `superpowers` in Antigravity Customizations / Marketplace; do not run `hermes` CLI commands |
| Load a skill by name | `skill_view("superpowers:<name>")` | Read the skill's `SKILL.md` path shown in the session skill list; never copy, patch, or vendor `superpowers` files |
| Subagent dispatch tool | `delegate_task` (`role`, `goal`, `context`) | `invoke_subagent` (`TypeName: "self"`, `Role`, `Prompt`, `Workspace: "inherit"` with the absolute worktree path included in `Prompt`) |
| Subagent workspace mode | `delegate_task` has no workspace flag; seeds the child's `session_cwd` from the parent by default — keep `delegation.worktree_isolation: false` in `config.yaml` so it never creates and auto-prunes an extra `subagent-<id>` worktree, and pass `worktree` explicitly so code, spec, plan, test, and SDD work runs in `<worktree>` (not the default `WORKSPACE PATH:` hint, while `.leap-aide/...` runtime state stays in `<repo>`) | Pass `Workspace: "inherit"` (never `"branch"` or `"share"`) and pass `worktree` explicitly in `Prompt` |
| Tools forbidden to child during gate handling | `clarify` | `ask_question` |
| Resume after a gate | Keep the old child stopped; dispatch a fresh child with `gate_answered` | Same as Hermes Agent: leave the old child stopped; invoke a fresh subagent with `gate_answered` |
| `live_transcript` field | Host-returned redacted operational log path | Pass `null` (`invoke_subagent` exposes no `live_transcript` path and wakes the parent reactively when finished) |
| Session history / DB note | Hermes profile's `state.db` | Host session transcript or logs |
| Terminal cwd behavior | Persistent across calls; pass `workdir=` or an explicit `cd` | New shell session per `run_command` call with no `workdir=` parameter; always prefix commands with `cd <worktree> && ...` or pass `-C <worktree>` |
| Long-blocking rule | Only a `delegate_task` child may run repeated polling or `sleep N` | Only a delegated subagent (`invoke_subagent` child) may run repeated polling or `sleep N`; never poll a subagent in a loop (wait for reactive wakeup) |
