---
title: Antigravity plugin packaging
---

<div align="center">

**English** | [中文](antigravity-plugin.zh-CN.md)

</div>

# Antigravity plugin packaging

wiserkit ships a **native Antigravity plugin manifest** at `.antigravity-plugin/plugin.json` alongside `.hermes-plugin/`. Placing the manifest inside `.antigravity-plugin/` makes the repository root serve as the Antigravity plugin root without interfering with Hermes discovery.

## Layout invariants

- `.antigravity-plugin/plugin.json` uses only the top-level fields recognized by Antigravity: `name`, `displayName`, `version`, `description`, `author`, `homepage`, `repository`, `logo`, `suggestedPrompts`, and `disabled`. Unknown top-level fields are silently discarded by the loader.
- **No root `plugin.json` or root `plugin.yaml`.** A root `plugin.yaml` would break Hermes' native plugin parser, and a root `plugin.json` would switch Hermes to the portable Agent Plugins v1 loader.
- Because the repository root is the plugin root, Antigravity automatically discovers all skill directories under `skills/` (`auto-fix-git-issue`, `using-attached-locals`, `using-browser-desktop`, and `using-container`). Only `auto-fix-git-issue` has been adapted for Antigravity in this change; the other three skills remain unchanged.

## Why no `hooks.json` in v1

- Antigravity natively injects full `SKILL.md` frontmatter (`name` and `description`) via progressive disclosure, so no startup bootstrap hook is needed.
- `invoke_subagent` wakes the parent session reactively when a subagent completes and does not return a `live_transcripts_hint` inviting `tail -f` polling.
- Antigravity hook `stdin` payloads expose no subagent identity flag (unlike Hermes' `platform == "subagent"`). A naive `PreToolUse` block on `sleep N` would risk blocking legitimate `sleep N` polling inside delegated subagents.

If real-world usage shows supervisor polling violations, a future change can evaluate tracking parent vs. child `conversationId` values before adding a root `hooks.json`.

## Skill adaptation

`auto-fix-git-issue` keeps its core pipeline harness-neutral and puts tool/CLI mappings in [`skills/auto-fix-git-issue/references/harness-adapters.md`](../skills/auto-fix-git-issue/references/harness-adapters.md):

- Checks the active session skill list (or Customizations / Marketplace) for `superpowers` skills instead of running `hermes plugins` commands.
- Maps subagent dispatch to `invoke_subagent` (`TypeName: "self"`, `Workspace: "inherit"`, worktree absolute path in `Prompt`) and forbids blocking on `ask_question` during gate handling (with gate reporting kept in the final reply text, not `send_message`).
- Passes `live_transcript: null` on Resume and documents that each `run_command` call starts a fresh shell session with no `workdir=` parameter.

## Validation

Offline gate (included in `tests/run-all.sh`):

```bash
python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v
```

Optional real-runtime validation when the `agy` CLI is available:

```bash
agy plugin validate --strict .
```

## Versioning

`.antigravity-plugin/plugin.json` is registered alongside `.hermes-plugin/plugin.yaml` in `.version-bump.json`. Use `scripts/bump-version.sh <X.Y.Z>`, `--check`, and `--audit` to keep both manifests synchronized.
