---
title: wiserkit
---

<div align="center">

**English** | [中文](README.zh-CN.md)

</div>

# wiserkit

Skill framework integrated with Hermes Agent and Google Antigravity. It **uses [superpowers] by name without modifying it**; superpowers files are never copied, read by path, or edited.

The first bundled skill is `auto-fix-git-issue`.

## Skills

| Skill | Invocation | What it does |
|---|---|---|
| `auto-fix-git-issue` | `skill_view("wiserkit:auto-fix-git-issue")` | Issue (GitHub/Gitea URL, Issue text, or another Issue system) → readiness gate → brainstorming spec → plan → delivery through the unmodified `superpowers:subagent-driven-development` (which ends by invoking `superpowers:finishing-a-development-branch` to create the PR). Three checkpoint summaries are synced back as Issue/PR comments: the approved spec, the plan, and the whole delivery; checkpoint 3's Delivery Summary includes the SDD final whole-branch review verdict, findings with resolution, and the scoped re-review outcome, with an optional collapsed details appendix for the original reports; adjudications and human-answer Rulings are synced to the Issue. |

On Hermes before 0.22, plugin skills are not listed in the system prompt's available-skills index, so the plugin injects a short hint with the bundled skill names and descriptions on the first turn and repairs that hint after a compaction if it was summarized away. On Hermes 0.22.0 and later, plugin skills are listed natively in the index (descriptions are clipped to 60 characters by default); the hint remains as a full-description supplement. A skill body is loaded only when you invoke it.

## Requirements

- Hermes Agent with native plugin support (`plugin.yaml` + `register(ctx)`).
- **superpowers** installed. Skills are invoked only by qualified name:

  ```bash
  hermes plugins install obra/superpowers --enable
  ```

- `gh` CLI on `PATH`, authenticated (`gh auth status`), for checkpoint/Ruling sync. If unavailable, uploads are skipped and the delivery notes say "not synced".
- Issue information sufficient for a quality Spec+Plan (target, intent, acceptance, constraints, scope), or gaps the human can fill. When incomplete, the skill asks the human first and then continues.

For the skill's own gates, delegation protocol, and recovery behavior, see [`skills/auto-fix-git-issue/SKILL.md`](skills/auto-fix-git-issue/SKILL.md) and [`references/subagent-dispatch.md`](skills/auto-fix-git-issue/references/subagent-dispatch.md).

## Install

```bash
# 1. superpowers first
hermes plugins install obra/superpowers --enable

# 2. this framework
hermes plugins install <owner>/wiserkit --enable
```

The GitHub repository must be named `wiserkit`. Hermes records the repository name when installing, while `.hermes-plugin/plugin.yaml` declares `name: wiserkit`; if the names differ, the plugin is installed but never enabled. Do not install with a repository subdirectory: that copies only `.hermes-plugin/`, and the sibling `skills/` tree must stay next to it.

Hermes may print a "no plugin.yaml / __init__.py" warning at install time. That is expected: the native manifest lives in `.hermes-plugin/`. Restart any active Hermes sessions after installing.

## Local development

Pick one:

- Symlink or copy this checkout to `~/.hermes/plugins/wiserkit`, then run `hermes plugins enable wiserkit`.
- Install it directly: `hermes plugins install file:///path/to/wiserkit --enable` (Hermes warns about `file://` sources).
- For project-local plugins, place it under `./.hermes/plugins/wiserkit` and set `HERMES_ENABLE_PROJECT_PLUGINS=1` (trust-gated).

Useful diagnostics:

```bash
HERMES_PLUGINS_DEBUG=1 hermes plugins list
hermes plugins doctor . --ci
```

`hermes plugins doctor` runs the real discovery, import, `register(ctx)`, hook, and skill registration checks. It is optional; the offline test suite covers the same contract without a working Hermes launcher.

## Layout

```text
wiserkit/
├── .antigravity-plugin/     # Antigravity native plugin manifest
├── .hermes-plugin/          # Hermes manifest + register(ctx)
├── .github/                 # PR / issue templates
├── docs/                    # testing, Hermes, and Antigravity plugin guides
├── scripts/                 # shell lint + version bump
├── skills/
│   └── auto-fix-git-issue/  # SKILL.md, prompts, references, upload_messages
└── tests/                   # offline gates
```

`skills/` is the source of truth. `.hermes-plugin/` and `.antigravity-plugin/` are thin harness adapters.

## Development gates

```bash
tests/run-all.sh
```

The runner covers:

| Gate | Command |
|---|---|
| Skill layout (no dev files) | `tests/skill-layout/test-no-dev-files-in-skills.sh` |
| Bilingual pairing records | `tests/i18n/test-check-translation-pairing.sh` |
| Skill size (under 20,000 bytes) | `tests/skill-size/test-skill-size.sh` |
| Shell lint helper | `tests/shell-lint/test-lint-shell.sh` |
| Version bump tooling | `tests/version-bump/test-bump-version.sh` |
| Hermes registration + bootstrap | `python3 -m unittest discover -s tests/hermes -t tests/hermes -p 'test_*.py' -v` |
| Antigravity manifest + layout invariants | `python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v` |
| `upload_messages` with fake `gh`/`gt` | `tests/auto-fix-git-issue/test-upload-messages.sh` |
| Repository shell lint | `scripts/lint-shell.sh` |

No network and no third-party tools are required. See [docs/testing.md](docs/testing.md).

## Versioning

`.hermes-plugin/plugin.yaml` and `.antigravity-plugin/plugin.json` are kept in sync through `.version-bump.json`.

```bash
scripts/bump-version.sh <X.Y.Z>   # bump + audit
scripts/bump-version.sh --check   # detect drift
scripts/bump-version.sh --audit   # find undeclared version strings
```

## Bilingual pairing

Every documentation pair is three files: `name.md`, `name.zh-CN.md`, and `name.i18n.yaml`. The record stores a sha256-16 digest of each heading's prose (fenced code excluded); it catches one-sided edits. Both sides must start with YAML frontmatter at byte 0 and carry a language switcher within the first 20 lines. Fenced code blocks must be byte-identical; they carry non-translatable facts.

After aligning both sides, re-record the hashes:

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

The gate is:

```bash
python3 scripts/check_translation_pairing.py --check-all
python3 scripts/check_translation_pairing.py --check-tree docs
python3 scripts/check_translation_pairing.py --check-tree skills
python3 scripts/check_translation_pairing.py --check-tree . --depth 1
```

`.github/` process templates are English-only: GitHub has no multilingual template mechanism, and a Chinese `PULL_REQUEST_TEMPLATE.zh-CN.md` would never be used. Issues and PRs may still be written in Chinese. Markdown generated by the superpowers workflow under `docs/superpowers/` is exempt working material.

## Runtime state

`auto-fix-git-issue` writes runtime state under `<repo>/.leap-aide/auto-fix-git-issue/`. That legacy directory name predates the `wiserkit` rename and is intentionally unchanged so skill behavior, session recovery, and tests remain identical.

## Harness support

Adapters currently target **Hermes Agent** (`.hermes-plugin/`) and **Google Antigravity** (`.antigravity-plugin/`). Adding another harness is a deliberate change that ships its own manifest directory, bootstrap (if needed), and integration tests; the `skills/` content is written to be reusable across adapters.

This repository currently has no `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `commands/`, `agents/`, `hooks/` directory, `hooks.json`, or `package.json`. See [docs/hermes-plugin.md](docs/hermes-plugin.md) for the Hermes adapter contract and [docs/antigravity-plugin.md](docs/antigravity-plugin.md) for the Antigravity adapter contract.

## Compatibility target

superpowers **7.0.2**; Hermes native plugin contract **0.20.5 through 0.23.3**. Because skills are invoked by name, no superpowers file layout is assumed.

[superpowers]: https://github.com/obra/superpowers
