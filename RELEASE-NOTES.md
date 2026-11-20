---
title: wiserkit Release Notes
---

<div align="center">

**English** | [中文](RELEASE-NOTES.zh-CN.md)

</div>

# Release Notes

## v0.1.0 (2026-11-20)

Initial wiserkit release.

- Added the `auto-fix-git-issue` skill: Issue → readiness gate → spec → plan → superpowers SDD delivery → PR, with three checkpoint summaries synced to Issue/PR comments.
- Added native Hermes packaging: `.hermes-plugin/plugin.yaml` plus `__init__.py`, which registers bundled skills and injects a compact first-turn skill hint.
- Added bilingual documentation (English + `.zh-CN.md` twins) with `*.i18n.yaml` hash records and a pairing checker.
- Added project scaffolding: MIT license, agent/contributor guidelines, docs, GitHub templates, and version bump tooling.
- Added offline test gates for skill layout and size, `upload_messages` with a fake `gh`, Hermes registration/bootstrap, shell lint, and version bumping; unified under `tests/run-all.sh`.
