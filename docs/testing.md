---
title: Testing
---

<div align="center">

**English** | [中文](testing.zh-CN.md)

</div>

# Testing

Every gate is offline and needs only Bash and Python 3's standard library. ShellCheck is optional; without it the shell linter falls back to `bash -n`.

## Run everything

```bash
tests/run-all.sh
```

The runner prints each suite, keeps going after failures, and exits non-zero if any suite fails.

## Suites

### `tests/skill-layout/test-no-dev-files-in-skills.sh`

- No `CREATION-LOG.md` or `test-*.md` file inside `skills/`; agents could mistake development material for live instructions.
- Bilingual pairing is enforced separately by `tests/i18n/`.

### `tests/i18n/test-check-translation-pairing.sh`

- Runs `scripts/check_translation_pairing.py` against the repository: `--check-all`, `--check-tree docs`, `--check-tree skills`, and `--check-tree . --depth 1`.
- `.github/` is excluded: its process templates are English-only, because GitHub has no multilingual template mechanism.
- Negative fixtures prove one-sided drift, missing companions or records, missing frontmatter or switchers, and drifted fenced code blocks all fail.
- Each `*.i18n.yaml` record stores a sha256-16 digest per heading-slug path for both sides. Fenced code blocks are excluded from prose hashes but must be byte-identical across the pair.

Re-record after aligning both sides:

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

### `tests/skill-size/test-skill-size.sh`

- `skills/*/SKILL.md` and `skills/*/SKILL.zh-CN.md` must be under 20,000 bytes each. Compaction can re-attach invoked skills truncated at that boundary, so content a skill only needs sometimes belongs in `references/`.

### `tests/shell-lint/test-lint-shell.sh`

- Uses a temporary fixture and a fake `shellcheck` on `PATH`.
- Verifies that `.sh` files and extensionless shebang scripts are scanned, Markdown and Python files are ignored, explicit-file mode works, a `bash -n` failure fails the run, and a missing `shellcheck` only warns.

### `tests/version-bump/test-bump-version.sh`

- Exercises bump, check, and audit against a fixture repository.
- Covers formatting preservation, non-string YAML rejection with no partial writes, invalid new versions, and audit boundary cases such as IP addresses.

### `tests/hermes/`

Python standard-library `unittest` suite. It loads `.hermes-plugin/__init__.py` by path and runs the real `register(ctx)` against a faithful fake context whose `register_skill` rejects non-`Path` values.

```bash
python3 -m unittest discover -s tests/hermes -t tests/hermes -p 'test_*.py' -v
```

Proves:

- Every `skills/*/SKILL.md` is registered as a `Path` with a non-empty frontmatter description.
- Only `pre_llm_call` is registered, matching `provides_hooks`.
- The first-turn hint contains the plugin name, skill name, description, and `skill_view` usage, but no skill body.
- Later turns return `None` unless a compaction repair or a dispatch stop reminder applies; `platform="subagent"` always returns `None`.
- A compaction summary that quotes the bootstrap marker is ignored, and repair happens once per compaction fingerprint.
- After a `delegate_task` dispatch result in a session that loaded `auto-fix-git-issue`, the hook injects a stop reminder; it survives the skill load being compacted away, does not mark a compaction repair, and does not leak to other sessions.
- Both install layouts resolve; a missing or empty skills tree fails loudly.
- The hint and the stop reminder stay under the Hermes context-spill limit.

### `tests/auto-fix-git-issue/test-upload-messages.sh`

- Fake `gh` via `PATH` shielding; no network.
- Covers the event/target matrix, YAML frontmatter markers (`stage`, `author`), visible headings, literal/file/stdin summaries, empty input, `gh` failure, and secret blocking before the CLI is invoked.

### `scripts/lint-shell.sh`

Repository-wide shell lint. It runs ShellCheck with `--severity=warning --external-sources --source-path=SCRIPTDIR` when installed, then `bash -n` on every shell file. Without ShellCheck it warns and still runs the syntax checks.

## Conventions

- No network access in tests.
- No pytest, jq, yq, node, or other runtime dependencies.
- New suites must be added to `tests/run-all.sh`.
- After editing either side of a bilingual pair, re-record it with `scripts/check_translation_pairing.py --write <anchor.md>`.
- Fixtures live in `mktemp` directories and are removed by a cleanup trap.
- Tests must pass without a git repository.

## Real Hermes validation (optional)

When a working Hermes launcher is available:

```bash
hermes plugins doctor . --ci
HERMES_PLUGINS_DEBUG=1 hermes plugins list
```

`doctor` runs the real discovery, manifest parsing, import, `register(ctx)`, hook registry, and skill registry checks. It is not a required gate because the launcher may be absent in development environments; the `tests/hermes/` suite covers the same contract offline.
