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
| Tools forbidden to child during gate handling | `clarify`, `send_message` | `ask_question`, `send_message` |
| Resume after a gate | Keep the old child stopped; dispatch a fresh child with `gate_answered` | Keep the same protocol: leave the old child stopped; invoke a fresh subagent with `gate_answered` |
| `live_transcript` field | Host-returned redacted operational log path | Pass `null` (`invoke_subagent` exposes no `live_transcript` path and wakes the parent reactively when finished) |
| Session history / DB note | Hermes profile's `state.db` | Host session transcript or logs |
| Terminal cwd behavior | Persistent across calls; pass `workdir=` or an explicit `cd` | New shell session per `run_command` call with no `workdir=` parameter; always prefix commands with `cd <worktree> && ...` or pass `-C <worktree>` |
| Long-blocking / stop rule | Only a `delegate_task` child may run repeated polling or `sleep N` | Only a delegated subagent (`invoke_subagent` child) may run repeated polling or `sleep N`; never poll a subagent in a loop (wait for reactive wakeup) |

## Hermes Agent commands

Check availability:

```bash
hermes plugins show superpowers
```

Install if missing:

```bash
hermes plugins install obra/superpowers --enable
```

## Runtime hook notes

- On Hermes Agent, `.hermes-plugin/__init__.py` injects a short `delegate_task` stop reminder on the dispatch result turn because Hermes' `delegate_task` result advertises `live_transcripts_hint` (which invites long-blocking `tail -f` polling).
- On Google Antigravity, v1 ships no `hooks.json`: Antigravity natively exposes full `SKILL.md` frontmatter via progressive disclosure, `invoke_subagent` does not return `live_transcripts_hint`, and hook stdin payloads expose no subagent identity flag (so a blind `PreToolUse` `sleep N` block would risk blocking legitimate `sleep N` polling inside subagents).
