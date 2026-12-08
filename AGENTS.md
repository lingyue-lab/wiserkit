---
title: wiserkit Contributor Guidelines
---

<div align="center">

**English** | [中文](AGENTS.zh-CN.md)

</div>

# wiserkit — Contributor Guidelines

## If you are an AI agent

Read this file and `.github/PULL_REQUEST_TEMPLATE.md` before doing anything. This repository is a behavior-shaping skill framework, not a generic codebase.

Before opening a PR you MUST:

1. Search open AND closed issues/PRs for the same problem. If a duplicate exists, stop and tell your human partner.
2. Verify the problem was actually experienced by your human partner. Do not submit speculative or theoretical fixes, and do not trawl the issue tracker for things to fix.
3. Disclose the model, harness, harness version, every installed plugin, and what your human partner asked you to do.
4. Show your human partner the complete diff and get explicit approval before submitting.
5. Keep one problem per PR. Split unrelated changes.

A human-authored summary under 200 words is required in the PR template. PRs that skip template sections, hide their authoring environment, or bundle unrelated changes are closed without review.

## Project shape

- **Harness support: Hermes today.** The current runtime packaging is `.hermes-plugin/plugin.yaml` + `.hermes-plugin/__init__.py` with `register(ctx)`. Do not add another harness manifest in an unrelated PR; adding a harness is a deliberate change that ships its own manifest directory, bootstrap, and end-to-end tests. The `skills/` content is written to be reusable across adapters, with harness-specific code kept in the adapter.
- `skills/` is the source of truth. A skill is `skills/<name>/SKILL.md` plus optional `references/`, `scripts/`, prompts, and templates.
- The plugin name is `wiserkit`; skills are invoked as `wiserkit:<name>` through Hermes' `skill_view`.
- superpowers is used only by qualified name (`superpowers:<name>`). Never read, copy, patch, or vendor its files.

## Runtime invariants

- Call `ctx.register_skill(name, Path(skill_md), description=...)`. Hermes 0.20.5 requires a `pathlib.Path`; a `str` raises inside Hermes and silently disables the whole plugin. Hermes 0.22.0+ normalizes `Path(path)`, but always pass `Path` so the same code keeps the 0.20.5 contract; tests mirror the strict behavior.
- Register only the hooks declared in `plugin.yaml`. The current hook is `pre_llm_call`, and `provides_hooks` must match.
- The hint is injected on the first turn and repaired after a compaction when the bootstrap marker is absent from non-summary history. The first-turn path stays guarded by `is_first_turn`; both paths must keep `platform != "subagent"`. Do not remove the subagent guard; delegated children would receive the controller hint. Keep the repair to one injection per session/compaction fingerprint.
- The hint contains names, descriptions, and invocation syntax only. Never embed a skill body. Keep it under 4,000 characters; Hermes spills injected context at 10,000.
- The same `pre_llm_call` hook injects a short `auto-fix-git-issue` stop reminder when the newest conversation message is a `delegate_task` dispatch result and the session loaded `wiserkit:auto-fix-git-issue`. The reminder carries the stop rule, not a skill body; it is not the bootstrap and must not mark a compaction repair. It keeps the subagent guard and stays under the 4,000-character bound. The reminder exists because the host's `delegate_task` result advertises `live_transcripts_hint` ("Read or `tail -f` ... at any time"), which competes with the skill rule.
- `_skills_dir()` must keep failing loudly when neither the clone layout (`../skills`) nor the flattened layout (`skills`) resolves.
- The GitHub repository must be named `wiserkit`. Hermes records the repository name when installing while discovery reads the manifest name; a mismatch leaves the plugin disabled. Do not use subdirectory installs.

## Skill rules

- `SKILL.md` and `SKILL.zh-CN.md` must stay under 20,000 bytes each (bytes, not characters). Move content a skill only needs sometimes into `references/`.
- Skill changes are behavior changes. Exercise the affected flow and include evidence in the PR. Do not restructure or reword skill prose to match a generic style guide.
- Keep machine literals identical across English and Chinese twins: event names, flags, hidden markers, stage names, `superpowers:` names, handoff fields, and paths.
- `.leap-aide/auto-fix-git-issue/...` is runtime state written by the skill. Never commit it. Its legacy name is intentional and is not part of the `wiserkit` rename.

## Markdown style

Write one line per paragraph, one line per list item, and one line per table row. Do not hard-wrap prose at a fixed column. Code blocks, tables, and the language-switcher block keep their own line structure; only prose is unwrapped. Markdown is read rendered, and a hard-wrapped source breaks at the author's column instead of the reader's while splitting one edited sentence across diff hunks.

## Tests

`tests/run-all.sh` is the gate:

| Suite | Proves |
|---|---|
| `tests/skill-layout/test-no-dev-files-in-skills.sh` | No development material inside `skills/` |
| `tests/i18n/test-check-translation-pairing.sh` | `*.i18n.yaml` hashes, frontmatter/switcher/code-fence invariants, one-sided drift, and tree completeness |
| `tests/skill-size/test-skill-size.sh` | Each `SKILL.md` / `SKILL.zh-CN.md` is under 20,000 bytes |
| `tests/shell-lint/test-lint-shell.sh` | The shell linter scans the right files and arguments |
| `tests/version-bump/test-bump-version.sh` | Version bump, drift detection, and audit behavior |
| `tests/hermes/` | Real `register(ctx)` against a faithful fake context: Path registration, descriptions, hook, bootstrap, compaction repair, dispatch stop reminder, layouts |
| `tests/auto-fix-git-issue/test-upload-messages.sh` | Upload matrix, markers, secret blocking, and failures with fake `gh`/`gt` |
| `scripts/lint-shell.sh` | Repository shell syntax (ShellCheck optional) |

Conventions:

- No network access in tests. Fake `gh`, `gt`, and `shellcheck` via `PATH` shielding.
- Python tests use the standard library `unittest`; do not add pytest, jq, yq, node, or other runtime dependencies.
- Fixtures live in `mktemp` directories with cleanup traps.
- Add every new suite to `tests/run-all.sh`.

`hermes plugins doctor . --ci` is an optional real-runtime check when a working Hermes launcher is available. It is not a required gate because the launcher can be absent in development environments.

## Versioning

`.hermes-plugin/plugin.yaml` is the single version source, registered in `.version-bump.json`.

```bash
scripts/bump-version.sh <X.Y.Z>   # bump + audit
scripts/bump-version.sh --check   # drift check
scripts/bump-version.sh --audit   # find undeclared version strings
```

Update `RELEASE-NOTES.md` and `RELEASE-NOTES.zh-CN.md` for user-visible changes.

## Bilingual pairing

Every documentation pair is `name.md` + `name.zh-CN.md` + `name.i18n.yaml`. The record stores per-heading prose hashes and catches one-sided edits. Both sides need YAML frontmatter at byte 0 and a language switcher in the first 20 lines; fenced code blocks must be byte-identical.

After aligning both sides, re-record the hashes:

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

Never hand-edit `*.i18n.yaml` hashes. The gate is `--check-all` plus `--check-tree docs`, `--check-tree skills`, and `--check-tree . --depth 1`, covered by `tests/i18n/`. `.github/` process templates are English-only (GitHub has no multilingual template mechanism); issues and PRs may still be written in Chinese. Markdown generated by the superpowers workflow under `docs/superpowers/` is exempt working material.

## Boundaries

- Zero third-party runtime dependencies.
- New harness adapters are added as deliberate, separately tested changes with their own adapter and tests.
- No domain-specific or personal skills in this framework without a decision; publish them separately.
- Do not bundle unrelated changes or fork-sync PRs.
