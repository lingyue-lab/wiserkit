# Antigravity Plugin Adapter & Harness-Neutral `auto-fix-git-issue` Design

Issue: https://github.com/lingyue-lab/wiserkit/issues/26

## Intent and Why

`wiserkit` currently ships only a native Hermes Agent plugin (`.hermes-plugin/`). `skills/auto-fix-git-issue` embeds Hermes-specific tool names, CLI commands, and terminal assumptions (`hermes plugins show/install superpowers`, `delegate_task`, `clarify`, `state.db`, `live_transcript`, persistent cwd with `workdir=`), preventing clean use on Google Antigravity.

The user wants `auto-fix-git-issue` usable on Antigravity as a **full native `.antigravity-plugin` plugin**, without breaking Hermes support or repository quality gates, and with harness-specific terminology neutralized in the skill documentation.

## Goals, Non-Goals, and Anti-Goals

### Goals

- Ship a valid native Antigravity plugin manifest at `.antigravity-plugin/plugin.json` using only supported top-level fields.
- Keep Hermes packaging and runtime behavior untouched (no root `plugin.json` / `plugin.yaml`; `.hermes-plugin/__init__.py` and `tests/hermes/` stay unchanged).
- Neutralize Hermes-only terms in `skills/auto-fix-git-issue/` (`SKILL.md`, `references/subagent-dispatch.md`, `references/isolated-worktree.md`, and their `.zh-CN.md` / `.i18n.yaml` twins), moving host-specific mappings into a new bilingual `references/harness-adapters.md`.
- Keep both `SKILL.md` and `SKILL.zh-CN.md` well under the 20,000-byte hard limit.
- Extend `scripts/bump-version.py` to support top-level JSON `"version"` string fields and track `.antigravity-plugin/plugin.json` in `.version-bump.json`.
- Add offline unit tests for `.antigravity-plugin/` in `tests/antigravity/test_plugin.py`, update `tests/auto-fix-git-issue/test-dispatch-reply-contract.sh` and `tests/version-bump/test-bump-version.sh`, and register the new suite in `tests/run-all.sh`.
- Document Antigravity plugin packaging in `docs/antigravity-plugin.md` (with `.zh-CN.md` and `.i18n.yaml`) and briefly update `README.md` and `RELEASE-NOTES.md` (and their bilingual twins).

### Non-Goals

- Adding `hooks.json` in v1.
- Adapting the other 3 bundled skills (`using-attached-locals`, `using-browser-desktop`, `using-container`) in this issue; Antigravity will discover them because they sit under `skills/`, and their content stays unchanged.
- Adding a root `plugin.json` or `plugin.yaml`.
- Adding third-party runtime dependencies or network access in tests.
- Running `agy plugin validate --strict` in this environment (`agy` CLI is absent here; documented as an optional real-runtime check).

### Anti-Goals

- Do not touch `.hermes-plugin/__init__.py`'s runtime `DISPATCH_STOP_REMINDER` or `_is_dispatch_result()` logic — Hermes genuinely needs `delegate_task` there.
- Do not break the 3 `goal: |` dispatch blocks or the 4-section `# Reply contract` (`## Kind`, `## Gate`, `## Supplement`, `## Handoff Path`) in `references/subagent-dispatch.md`.
- Do not add a blind `PreToolUse` `sleep N` blocker in Antigravity without parent-vs-child identity differentiation.
- Do not modify or vendor `superpowers` files.

## Constraints

- **No root manifest collision:** Per `docs/hermes-plugin.md`, adding a root `plugin.yaml` or `plugin.json` breaks Hermes native plugin loading. `.antigravity-plugin/plugin.json` keeps the repo root as a native Antigravity plugin without conflicting with Hermes.
- **Strict Antigravity `plugin.json` schema:** Only allowed top-level fields may be used: `name`, `displayName`, `version`, `description`, `author`, `homepage`, `repository`, `logo`, `suggestedPrompts`, `disabled`. Unknown fields are silently discarded.
- **Skill byte cap:** `SKILL.md` (currently 19,879 B) and `SKILL.zh-CN.md` (currently 18,828 B) must stay under 20,000 bytes each (`tests/skill-size/test-skill-size.sh`).
- **Bilingual pairing:** Every `.md` pair outside `.github/` and `docs/superpowers/` requires matching `.zh-CN.md` and `*.i18n.yaml` generated via `python3 scripts/check_translation_pairing.py --write <anchor.md>`. Fenced code blocks and machine literals must match byte-for-byte.
- **Unwrapped Markdown prose:** One line per paragraph, list item, and table row.
- **Version sync:** `.version-bump.json` tracks all versioned manifests; `scripts/bump-version.py` uses Python stdlib only, performs preflight checks before writing, writes atomically, and preserves formatting / line endings.
- **Zero third-party dependencies / offline tests:** Python tests use `unittest` only.

## Approaches Considered

1. **Workspace-only `.agents/skills.json`:** Zero duplication and tiny diff, but not an installable/distributable plugin. Rejected because the user explicitly requested a full `.antigravity-plugin` plugin.
2. **Full `.antigravity-plugin/` + `hooks.json` guard:** Closest runtime parity to Hermes' `DISPATCH_STOP_REMINDER`, but Antigravity already provides native progressive disclosure (no bootstrap needed) and `invoke_subagent` returns no `live_transcripts_hint`. Crucially, Antigravity hook stdin payloads expose no `platform == "subagent"` / `isSubagent` flag, so a naive `PreToolUse` `sleep N` block would risk blocking legitimate `sleep N` polling inside subagents. Rejected for v1; can be revisited if real-world usage shows supervisor polling violations.
3. **Full `.antigravity-plugin/` without `hooks.json` + harness-neutral skill docs (Chosen):** Provides complete native Antigravity plugin packaging, keeps Hermes completely safe, eliminates the `hooks.json` subagent-misclassification risk, and cleans up `SKILL.md` byte pressure while making future harness adapters straightforward.

## Detailed Design

### 1. `.antigravity-plugin/plugin.json`

Place `.antigravity-plugin/plugin.json` at the repo root so the repo root serves as the Antigravity plugin root (exposing `skills/` directly):

```json
{
  "name": "wiserkit",
  "displayName": "WiserKit",
  "version": "0.1.0",
  "description": "End-to-end workflow skills for AI coding agents, including automated Issue-to-PR delivery via auto-fix-git-issue.",
  "author": {
    "name": "LeapAide"
  },
  "repository": "https://github.com/lingyue-lab/wiserkit",
  "suggestedPrompts": [
    "Use auto-fix-git-issue to deliver a GitHub or Gitea Issue end to end",
    "Run auto-fix-git-issue to check whether an Issue has enough detail before starting",
    "Continue an in-progress auto-fix-git-issue pipeline from its latest handoff"
  ]
}
```

- Exact `version` matches `.hermes-plugin/plugin.yaml` (`"0.1.0"`).
- No `hooks.json`, no root `plugin.json`, no root `plugin.yaml`.
- No unknown top-level keys.

### 2. Version Bump Tooling (`scripts/bump-version.py` & `.version-bump.json`)

- Add `.antigravity-plugin/plugin.json` with `"field": "version"` to `.version-bump.json`.
- Extend `scripts/bump-version.py` to dispatch by suffix: `.yaml`/`.yml` uses the existing `parse_yaml_target`, `.json` uses a new `parse_json_target(path, field)`.
- `parse_json_target` requirements:
  - Only supports `field == "version"`.
  - Parses the file with `json.loads` to validate valid JSON, top-level `dict`, and `isinstance(data.get("version"), str)` (non-empty string, rejecting missing, non-string, or numeric values).
  - Locates the single top-level `"version": "<value>"` occurrence with a line-level regex (only matching top-level indentation / non-nested key — or reliably matching via JSON structure + exact regex span) so bumping replaces only the version string value and preserves indentation, key ordering, trailing newline, and CRLF/LF endings. Specifically: track brace depth (ignoring strings/escapes) or verify the exact match count at depth 1 is exactly 1; reject ambiguous layouts loudly.
  - Shares `atomic_write`, rollback on error, `check_targets`, and `audit` with YAML targets.
- Add JSON test cases to `tests/version-bump/test-bump-version.sh`: happy-path check/bump/audit across YAML + JSON together, preserving JSON formatting & CRLF, rejecting non-string JSON `"version"`, rejecting missing JSON `"version"`, rejecting invalid JSON, drift detection between YAML and JSON, and preflight preventing partial writes when JSON target is invalid.

### 3. Skill Layer: `skills/auto-fix-git-issue/`

#### New bilingual reference: `references/harness-adapters.md` (+ `.zh-CN.md` + `.i18n.yaml`)

Contains the concise, authoritative adapter table for Hermes Agent and Google Antigravity:

| Concern | Hermes Agent | Google Antigravity |
|---|---|---|
| Plugin discovery / check for `superpowers` | `hermes plugins show superpowers` | Check active session skills list for `brainstorming`, `writing-plans`, `subagent-driven-development`, `finishing-a-development-branch`, `using-git-worktrees` (or inspect installed plugins in Customizations / Marketplace) |
| Install `superpowers` if missing | `hermes plugins install obra/superpowers --enable` | Guide the user to install/enable `superpowers` in Antigravity Customizations / Marketplace (do not run `hermes` CLI) |
| Load a skill by name | `skill_view("superpowers:<name>")` | Read the skill's `SKILL.md` path shown in the session skill list (never vendor/copy `superpowers` files) |
| Subagent dispatch tool | `delegate_task` (`role`, `goal`, `context`) | `invoke_subagent` (`TypeName: "self"`, `Role`, `Prompt`, `Workspace: "inherit"` with absolute worktree path in `Prompt`) |
| Tools forbidden to child during gate handling | `clarify`, `send_message` | `ask_question`, `send_message` |
| Resume after gate | Stop old child; dispatch a fresh child with `gate_answered` | Keep the same protocol: leave old child stopped; invoke a fresh subagent with `gate_answered` |
| `live_transcript` field | Host-returned redacted operational log path | Pass `null` (`invoke_subagent` exposes no `live_transcript` path and wakes parent reactively) |
| Session history / DB note | Hermes profile's `state.db` | Host session transcript / logs |
| Terminal cwd behavior | Persistent across calls; pass `workdir=` or explicit `cd` | New shell session per `run_command` call; no `workdir=` parameter — always use `cd <worktree> && ...` or `-C <worktree>` |
| Long-blocking / stop rule | Only a `delegate_task` child may run repeated polling or `sleep N` | Only a delegated subagent (`invoke_subagent` child) may run repeated polling or `sleep N`; never poll a subagent in a loop (wait for reactive wakeup) |

Also include a short note that `.hermes-plugin/` retains Hermes' runtime `delegate_task` stop reminder because Hermes' `delegate_task` result advertises `live_transcripts_hint`, while Antigravity v1 ships no `hooks.json`.

#### `SKILL.md` & `SKILL.zh-CN.md` (and `.i18n.yaml`)

- Replace the `hermes plugins show superpowers` / `hermes plugins install obra/superpowers --enable` code blocks in `## When to use` with host-neutral guidance pointing to `./references/harness-adapters.md` (and `./references/harness-adapters.zh-CN.md` on the Chinese side), keeping the DOT diagram intact.
- Replace `` `delegate_task` child `` / `` `delegate_task` `` in the no-long-blocking rule with neutral phrasing (e.g., ``delegated subagent`` / ``委派的子代理``) pointing to the adapter guide for each host's dispatch tool (`delegate_task` on Hermes, `invoke_subagent` on Antigravity).
- Keep the exact `sleep N` and `cd ... && sleep N ...` literals in both twins.
- Verify byte sizes stay well under 20,000 bytes (removing the Hermes CLI blocks frees extra headroom).

#### `references/subagent-dispatch.md` & `.zh-CN.md` (and `.i18n.yaml`)

- Preserve the exact 3 `goal: |` blocks (`brainstorming`, `writing-plans`, `Resume Dispatch`) and the exact 4-section `# Reply contract` (`## Kind`, `## Gate`, `## Supplement`, `## Handoff Path`).
- Neutralize:
  - `Do not use clarify / send_message.` -> `Do not use the host's user-question tool (e.g. clarify / ask_question) or send_message.`
  - `(the Hermes profile's state.db)` -> `(the host session database or transcript)`
  - `live_transcript` description: clarify that on hosts without a dispatch live transcript (such as Antigravity), pass `null`, and retain the exact Hermes path note as a Hermes example.
  - Note in `## Dispatch` that parameter mapping (`role`/`goal`/`context` vs `invoke_subagent` `Prompt`) lives in `./harness-adapters.md`.

#### `references/isolated-worktree.md` & `.zh-CN.md` (and `.i18n.yaml`)

- Update the cwd pitfall bullet (line 39) to cover both host behaviors:
  - Hosts with persistent cwd (e.g., Hermes): stale cwd can silently write briefs/packages outside `<worktree>`; pass `workdir=` or an explicit `cd`.
  - Hosts with non-persistent cwd per command (e.g., Antigravity `run_command`): working directory does not persist across calls and there is no `workdir=` parameter, so every command must use `cd <worktree> && ...` or `-C <worktree>`.

### 4. Tests & Gate

#### Update `tests/auto-fix-git-issue/test-dispatch-reply-contract.sh`

- Keep all existing checks for the 3 `goal: |` blocks, 4-section reply contract, `long-blocking tasks` / `长时间阻塞任务`, `sleep N`, and `cd ... && sleep N ...`.
- Update the `SKILL.md` / `SKILL.zh-CN.md` assertions from literal `delegate_task` to the neutralized phrasing (`delegated subagent` / `委派的子代理`).
- Add assertions checking that `references/harness-adapters.md` and `references/harness-adapters.zh-CN.md` exist and map both `delegate_task` (Hermes) and `invoke_subagent` (Antigravity), plus `ask_question` and `clarify`, and document non-persistent `run_command` cwd.

#### New `tests/antigravity/test_plugin.py`

Pure stdlib `unittest` suite mirroring `tests/hermes/test_plugin.py`:

- Manifest exists at `.antigravity-plugin/plugin.json` and parses as valid JSON object.
- No root `plugin.json` or root `plugin.yaml` exists (protects Hermes invariant).
- No `hooks.json` exists in v1 (or validate explicit v1 contract — wait: keep test focused on invariants: valid schema, allowed top-level fields only, `name == "wiserkit"`, `version` is semver string matching `.hermes-plugin/plugin.yaml`, non-empty `description`, `suggestedPrompts` is list of 1–3 non-empty strings).
- Repo-root `skills/` contains discoverable skill directories (`SKILL.md` with non-empty `name` and `description` frontmatter, including `auto-fix-git-issue`).
- `.version-bump.json` tracks `.antigravity-plugin/plugin.json` with `field == "version"`.
- Confirm `.antigravity-plugin/plugin.json` version matches `.hermes-plugin/plugin.yaml` version.

#### Register in `tests/run-all.sh`

- Add `run_suite "antigravity-plugin" env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "$REPO_ROOT/tests/antigravity" -t "$REPO_ROOT/tests/antigravity" -p 'test_*.py' -v`.
- Update the final summary count from `(10)` to `(11)`.

### 5. Documentation

- `docs/antigravity-plugin.md` (+ `.zh-CN.md` + `.i18n.yaml`): explain `.antigravity-plugin/plugin.json` layout, why no root `plugin.json`/`plugin.yaml` or `hooks.json`, how Antigravity discovers `skills/` (all 4 skills exposed; `auto-fix-git-issue` adapted in this change), local install/validation (`agy plugin validate --strict` as optional real-runtime check, offline `tests/antigravity/` gate), and versioning.
- `README.md` (+ `.zh-CN.md` + `.i18n.yaml`): brief update noting Antigravity plugin support alongside Hermes.
- `RELEASE-NOTES.md` (+ `.zh-CN.md` + `.i18n.yaml`): add an `Unreleased` or note entry for Antigravity plugin support and `auto-fix-git-issue` harness neutralization (without bumping version unless requested — keep version at `0.1.0`).

## Left to the Builder

- Exact wording of `references/harness-adapters.md` and `docs/antigravity-plugin.md` (and their Chinese twins), keeping all machine literals identical across twins and prose unwrapped.
- Exact regex/scanner implementation for `parse_json_target` in `scripts/bump-version.py` (must be pure stdlib, reject nested-only/duplicate/non-string `"version"`, preserve formatting and line endings).
- Exact wording of `README.md` / `RELEASE-NOTES.md` updates.

## Verification

- `tests/run-all.sh` passes (all 11 suites: `skill-layout`, `i18n-pairing`, `skill-size`, `shell-lint`, `version-bump`, `hermes-plugin`, `antigravity-plugin`, `upload-messages`, `dispatch-reply-contract`, `summary-language`, `shell-lint-repo`).
- `scripts/bump-version.sh --check` and `scripts/bump-version.sh --audit` exit 0.
- Note in final report that `agy plugin validate --strict` was not executed because `agy` is unavailable in this environment.
