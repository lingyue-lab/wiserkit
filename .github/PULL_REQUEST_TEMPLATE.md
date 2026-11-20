## Submitter identity

PRs and reviews may be written in English or Chinese; maintainers will respond in the same language.

- Model:
- Harness and harness version:
- Installed plugins:
- What your human partner asked you to do:

## Human-authored summary (under 200 words)

<!-- Written by your human partner. Agent-written summaries are closed. -->

## Problem

What concrete session, failure, or friction motivated this change? Link the issue if one exists.

## Change

What did you change, and why is this the right layer for it?

## Harness checklist

- [ ] No other harness manifest or directory added unless harness support is this PR's explicit purpose (`.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `commands/`, `agents/`, `hooks/`, `package.json`)
- [ ] `.hermes-plugin/plugin.yaml` and `register(ctx)` agree, including `provides_hooks`
- [ ] `ctx.register_skill` receives a `pathlib.Path`
- [ ] The first-turn hint contains names/descriptions only, stays under 4,000 characters, and keeps the `is_first_turn` / `platform != "subagent"` guards
- [ ] `.leap-aide/` runtime state is not committed

## Tests

- [ ] `tests/run-all.sh` passes
- [ ] New or changed behavior has a test
- [ ] No network access or third-party runtime dependency added

## Bilingual

- [ ] Every new or edited documentation pair outside `.github/` has a non-empty `.zh-CN.md` twin and an up-to-date `*.i18n.yaml` record (`scripts/check_translation_pairing.py --write <anchor.md>`)
- [ ] Frontmatter, switcher links, and fenced code blocks satisfy the pairing gate (`--check-all` / `--check-tree`)

## Versioning

- [ ] `scripts/bump-version.sh --check` passes
- [ ] `RELEASE-NOTES.md` and its twin are updated for user-visible changes

## Review

- [ ] One problem per PR; unrelated changes are split out
- [ ] Open and closed issues/PRs were searched for duplicates
- [ ] Markdown prose is unwrapped (one line per paragraph, list item, and table row)
- [ ] A human reviewed the complete diff before submission
