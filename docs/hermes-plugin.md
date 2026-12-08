---
title: Hermes plugin packaging
---

<div align="center">

**English** | [中文](hermes-plugin.zh-CN.md)

</div>

# Hermes plugin packaging

wiserkit currently ships a **native Hermes plugin**. The current manifest is `.hermes-plugin/plugin.yaml`; the current entry point is `.hermes-plugin/__init__.py` with `register(ctx)`. This document covers the Hermes adapter. No other harness is wired today; an additional adapter would ship its own manifest directory and integration tests.

## Why `.hermes-plugin/`

Hermes scans `<plugins-root>/<plugin>/plugin.yaml`, plus one category level (`<plugins-root>/<category>/<plugin>/plugin.yaml`). After `hermes plugins install <owner>/wiserkit`, the installed tree is:

```text
~/.hermes/plugins/wiserkit/
├── .hermes-plugin/
│   ├── plugin.yaml
│   └── __init__.py
└── skills/
    └── auto-fix-git-issue/
        └── SKILL.md
```

Discovery recurses one level into `.hermes-plugin` and loads the manifest and module. The runtime key is `wiserkit/.hermes-plugin`; the skill namespace comes from the manifest's `name` field (`wiserkit`), so skills load as `wiserkit:auto-fix-git-issue`.

Hermes does not read other harness manifest directories such as `.claude-plugin/` and never translates them. This repository currently contains no `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, or `marketplace.json`; any additional harness adapter brings its own manifest directory.

## Install-name invariant

At install time Hermes records the **repository name**, while discovery later reads the **manifest name**. Both must be `wiserkit`, or the plugin installs but never enables. Therefore:

- Name the GitHub repository `wiserkit`.
- Do not install with a repository subdirectory (`owner/repo/subdir`); only `.hermes-plugin/` would be copied and the sibling `skills/` lookup would fail.
- Do not add a root `plugin.yaml` or root `plugin.json`. A root `plugin.yaml` would be parsed as a native plugin with a missing `__init__.py`; a root `plugin.json` would switch Hermes to the portable Agent Plugins v1 loader.

Hermes may print a "no plugin.yaml / __init__.py" warning at install time. That is expected for this layout.

## Manifest

```yaml
name: wiserkit
version: "<version>"
description: WiserKit skills and workflow bootstrap for Hermes Agent
author: LeapAide
manifest_version: 1
license: MIT
provides_hooks:
  - pre_llm_call
tags:
  - hermes
  - skills
  - workflow
```

`provides_hooks` must list exactly the hooks registered by `register(ctx)`. `version` is a quoted YAML string and is the live value consumed by `.version-bump.json`.

## Registration

```python
for name, skill_md, description in skills:
    ctx.register_skill(name, Path(skill_md), description=description)
```

- **`pathlib.Path` is required on Hermes 0.20.5.** Passing a `str` raises inside Hermes and silently disables the entire plugin. Hermes 0.22.0+ normalizes `Path(path)`, but pass `Path` so the same code keeps the 0.20.5 contract.
- The description comes from each `SKILL.md` frontmatter. `register_skill` defaults it to `""`, which leaves the skill blank in Hermes' catalogue.
- `_skills_dir()` supports two layouts: `.hermes-plugin/` with a sibling `../skills` (git-clone install), and `skills/` next to the module (flattened install). If neither resolves, it raises `RuntimeError`; a silent skip would make a broken install look healthy.
- The module uses only the Python standard library and no relative imports; Hermes derives the module identity from the `wiserkit/.hermes-plugin` key.

## Skill discovery and compaction recovery

Hermes 0.20.5 through 0.21.x do not list plugin skills in the system prompt's `<available_skills>` index. Hermes 0.22.0 and later do: plugin skills appear under a `plugin` category with the qualified `plugin:skill` name, and their description is clipped by `skills.index_desc_limit` (60 characters by default). The plugin therefore uses one version-independent path: the first-turn hint below, plus a repair after a compaction when the hint was summarized away.

The plugin registers one `pre_llm_call` hook:

```text
<EXTREMELY_IMPORTANT>
wiserkit:skill bootstrap for hermes

The wiserkit plugin is installed in this Hermes session.
Bundled skills:
- wiserkit:auto-fix-git-issue — <frontmatter description>

Load one with skill_view("wiserkit:<skill-name>"), for example
skill_view("wiserkit:auto-fix-git-issue").
Read a supporting file with
skill_view("wiserkit:<skill-name>", file_path="references/...").
The wiserkit skills directory is: <absolute path>
</EXTREMELY_IMPORTANT>
```

- The hint contains names and descriptions only; it never embeds a skill body. Loading a skill stays opt-in.
- The same hook injects a separate stop reminder when the newest conversation message is a `delegate_task` dispatch result and the session has loaded `wiserkit:auto-fix-git-issue`. The reminder carries that skill's no-long-blocking rule (repeated polling and any single action containing `sleep N`, e.g. `cd ... && sleep N ...`, run only in a `delegate_task` child, so child results arrive promptly), not a skill body. It is not the bootstrap hint, does not mark a compaction repair, keeps the `platform != "subagent"` guard, and stays under the 4,000-character bound.
- On the first turn, the hook returns `{"context": ...}` only when `is_first_turn` is true and `platform != "subagent"`. Delegated children run with `platform="subagent"` and must not receive the controller hint.
- On later turns, the hook returns context only when the bootstrap marker is absent from non-summary messages and this session/compaction has not been repaired yet; a resumed session or a plugin loaded mid-session starts unrepaired. The repair reads `api_content` (the exact API bytes) when present, ignores marker text inside the summary itself, and records a summary fingerprint per session so a host that does not replay `api_content` still gets at most one repair per compaction; the record is bounded to 128 sessions.
- On Hermes 0.22.0 and later, the native index makes the hint redundant for discovery, but the hint still carries the full description beyond the 60-character index clip. The plugin does not register a system prompt section and does not branch on the Hermes version.
- The hook accepts `**kwargs` so Hermes can add new payload fields without breaking the plugin.
- Hermes spills injected context above 10,000 characters. The plugin raises if the hint reaches that limit; tests enforce a tighter 4,000-character bound.

## Version compatibility

| Hermes | Plugin skills in `<available_skills>` | Skill index delta | Discovery path |
|---|---|---|---|
| 0.20.5–0.21.x | no | no | first-turn hint + compaction repair |
| 0.22.0–0.23.3 | yes (`plugin:skill`, clipped description) | yes | native index; hint remains a full-description supplement |

The plugin uses only the API intersection: `register_skill(name, Path(...), description=...)` and `register_hook("pre_llm_call", callback)`. `provides_hooks` stays `[pre_llm_call]`; hooks are never registered conditionally. Do not parse `hermes_cli.__version__` (current builds resolve it lazily and a source checkout can report `0.0.0`) and do not depend on private prompt-builder symbols. Hermes 0.23.3's developer guide still says plugin skills are not indexed; the code and the `register_skill` docstring are authoritative.

## Local development

Choose one:

- Symlink or copy the checkout to `~/.hermes/plugins/wiserkit`, then run `hermes plugins enable wiserkit`.
- `hermes plugins install file:///path/to/wiserkit --enable` (Hermes warns about `file://` sources).
- Put it under `./.hermes/plugins/wiserkit` and set `HERMES_ENABLE_PROJECT_PLUGINS=1` (trust-gated).

Diagnostics:

```bash
HERMES_PLUGINS_DEBUG=1 hermes plugins list
hermes plugins doctor . --ci
```

`doctor` runs the real discovery, manifest parser, import, `register(ctx)`, hook registry, and skill registry, using a temporary `HERMES_HOME`. It is the best end-to-end check when a working launcher is available. The offline `tests/hermes/` suite covers the same contract when it is not.

## Versioning

`.hermes-plugin/plugin.yaml` is the single version source. `package.json` is intentionally absent today; a harness adapter can add one if it needs it.

```bash
scripts/bump-version.sh <X.Y.Z>
scripts/bump-version.sh --check
scripts/bump-version.sh --audit
```

The bump tool checks every declared manifest before writing, preserves YAML quoting and inline comments, and writes atomically.

## Runtime state

`auto-fix-git-issue` writes handoffs and checkpoints under `<repo>/.leap-aide/auto-fix-git-issue/`. That directory name predates the `wiserkit` rename and is intentionally unchanged: it is a behavior literal in the skill, references, prompts, and tests. Do not rename it as part of plugin packaging work.
