# Antigravity Plugin Adapter & Harness-Neutral `auto-fix-git-issue` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Package `wiserkit` as a native `.antigravity-plugin` plugin (no `hooks.json`), extend version bump tooling for JSON manifests, and neutralize Hermes-only terminology in `skills/auto-fix-git-issue/` with bilingual Hermes/Antigravity adapter documentation and full offline test coverage.

**Architecture:** Place `.antigravity-plugin/plugin.json` in a subdirectory so the repository root serves as the Antigravity plugin root without adding a root `plugin.json`/`plugin.yaml` (preserving Hermes' native loader). Keep `.hermes-plugin/` and `tests/hermes/` completely untouched, move host-specific guidance from `skills/auto-fix-git-issue/SKILL.md` into a new bilingual `references/harness-adapters.md`, and extend `scripts/bump-version.py` with stdlib-only JSON top-level `"version"` support so both manifests stay synchronized via `.version-bump.json`.

**Tech Stack:** Python 3 standard library (`json`, `unittest`, `re`, `tempfile`, `os`, `pathlib`), Bash, Markdown with `scripts/check_translation_pairing.py` (`*.i18n.yaml`).

**Spec:** [2026-12-22-antigravity-plugin-design.md](file:///media/data/projects/wiserkit/docs/superpowers/specs/2026-12-22-antigravity-plugin-design.md)

## Global Constraints

- No root `plugin.json` or root `plugin.yaml` anywhere at repo root (protects Hermes native plugin loader).
- `.antigravity-plugin/plugin.json` may contain only allowed Antigravity top-level fields: `name`, `displayName`, `version`, `description`, `author`, `homepage`, `repository`, `logo`, `suggestedPrompts`, `disabled`.
- No `hooks.json` in v1 (Antigravity natively discovers skills, `invoke_subagent` exposes no `live_transcripts_hint`, and hook stdin lacks a subagent identity flag).
- Do not modify `.hermes-plugin/` or `tests/hermes/`.
- Do not modify `skills/using-attached-locals`, `skills/using-browser-desktop`, or `skills/using-container`.
- Do not modify, read, copy, or vendor `superpowers` files.
- `SKILL.md` and `SKILL.zh-CN.md` must each stay under 20,000 bytes.
- Every doc pair outside `.github/` and `docs/superpowers/` requires `name.md` + `name.zh-CN.md` + `name.i18n.yaml` updated via `python3 scripts/check_translation_pairing.py --write <anchor.md>`, with byte-identical fenced code blocks and machine literals.
- Markdown prose is unwrapped (one line per paragraph, list item, and table row).
- Zero third-party runtime dependencies and zero network access in tests.

## Review Focus

1. JSON manifest with a nested `"version"` key alongside (or instead of) a top-level `"version"` — `parse_json_target` must target only depth-1 `"version"` and reject a manifest missing top-level `"version"`. (Pinned in Task 1)
2. JSON manifest whose `"description"` or another string value contains escaped quotes and `"version": "1.0.0"` text — the JSON span scanner must skip string literals cleanly and never corrupt non-version fields. (Pinned in Task 1)
3. `.antigravity-plugin/plugin.json` containing an unknown top-level key (e.g., `"skills"`) — `tests/antigravity/test_plugin.py` must reject keys outside the allowed schema set. (Pinned in Task 2)
4. `SKILL.md` / `SKILL.zh-CN.md` approaching or exceeding 20,000 bytes — Task 3 explicitly removes the Hermes CLI blocks and verifies `tests/skill-size/test-skill-size.sh`. (Pinned in Task 3)
5. One-sided bilingual edits or mismatched fenced code blocks / machine literals across `.md` and `.zh-CN.md` — Tasks 3 and 4 regenerate `*.i18n.yaml` and run `tests/i18n/test-check-translation-pairing.sh`. (Pinned in Tasks 3 & 4)

---

### Task 1: Add JSON manifest support to `scripts/bump-version.py`

**Files:**
- Modify: `scripts/bump-version.py`
- Test: `tests/version-bump/test-bump-version.sh`

**Interfaces:**
- Consumes: existing `BumpError`, `fail`, `atomic_write`, `check_targets`, `audit`, `command_bump`, `read_targets`.
- Produces:
  - `parse_json_target(path: Path, field: str) -> dict` returning `{"path": path, "text": text, "start": int, "end": int, "value": str, "kind": "json"}` (or YAML targets carry `"kind": "yaml"`).
  - `render_bumped_text(target: dict, new_version: str) -> str` handling both `"yaml"` and `"json"` targets while preserving exact formatting, indentation, key ordering, trailing newline, and CRLF/LF line endings.

- [ ] **Step 1: Add failing JSON test cases to `tests/version-bump/test-bump-version.sh`**

Append cases covering:
- Combined YAML + JSON repo (`plugin.yaml` + `.antigravity-plugin/plugin.json` both at `1.2.3`): `--check`, `--audit`, and bump to `2.3.4` update both files, preserve JSON indentation/key order/trailing newline, and pass post-bump `--check`.
- JSON CRLF preservation (`\r\n` retained after bump).
- JSON manifest with nested `{"nested": {"version": "9.9.9"}, "version": "1.2.3"}` updates ONLY the top-level `"version"` and leaves `nested.version` at `"9.9.9"`.
- JSON manifest with only a nested `"version"` (no top-level `"version"`) exits `1`.
- JSON manifest whose `"description"` contains `\"version\": \"1.2.3\"` updates only the real top-level `"version"` and preserves `"description"` verbatim.
- Non-string JSON `"version": 123` exits `1` and leaves file unchanged.
- Invalid JSON exits `1` and leaves file unchanged.
- Preflight prevents writing YAML when JSON target is invalid.
- Drift between YAML (`1.2.3`) and JSON (`7.8.9`) exits `1` with `DRIFT DETECTED`.

- [ ] **Step 2: Run `bash tests/version-bump/test-bump-version.sh` to verify failure**

Expected: FAIL because `bump-version.py` rejects `.json` with `unsupported manifest format`.

- [ ] **Step 3: Implement `parse_json_target(path, field)` and JSON dispatch in `scripts/bump-version.py`**

- Update `parse_yaml_target` return dict to include `"kind": "yaml"`.
- Implement a small stdlib string/brace-depth scanner `_find_json_top_level_version_spans(text)` that walks characters tracking `depth` (`{` increments, `}` decrements, respecting double-quoted strings and `\` escapes), detects depth-1 object keys equal to `"version"`, verifies there is exactly one match, and captures the exact `(start, end)` character offsets of its string literal contents (inside the quotes).
- In `parse_json_target(path, field)`: verify `field == "version"`, parse with `json.loads` to confirm valid JSON, top-level `dict`, and non-empty `isinstance(data.get("version"), str)`, locate the unique span with `_find_json_top_level_version_spans`, and return `{"path": path, "text": text, "start": start, "end": end, "value": data["version"], "kind": "json"}`.
- Update `read_targets(config)` to dispatch `.yaml`/`.yml` → `parse_yaml_target`, `.json` → `parse_json_target`, otherwise `fail(f"unsupported manifest format: {path}")`.
- Update `render_bumped_text(target, new_version)` to replace `text[:start] + new_version + text[end:]` when `target["kind"] == "json"`. (Note: `NEW_VERSION_RE` only allows `[0-9A-Za-z.+-]`, so JSON escaping is never altered.)

- [ ] **Step 4: Run `bash tests/version-bump/test-bump-version.sh`**

Expected: PASS with all existing and new JSON assertions green.

- [ ] **Step 5: Commit Task 1**

```bash
git add scripts/bump-version.py tests/version-bump/test-bump-version.sh
git commit -m "Support JSON version manifests in bump-version.py"
```

---

### Task 2: Add `.antigravity-plugin/plugin.json`, version tracking, and offline tests

**Files:**
- Create: `.antigravity-plugin/plugin.json`
- Modify: `.version-bump.json`
- Create: `tests/antigravity/test_plugin.py`
- Modify: `tests/run-all.sh`

**Interfaces:**
- Consumes: Task 1's JSON support in `scripts/bump-version.py` and `.hermes-plugin/plugin.yaml`'s version (`"0.1.0"`).
- Produces: `.antigravity-plugin/plugin.json` matching the exact schema in the spec, tracked in `.version-bump.json`, verified by `tests/antigravity/test_plugin.py` and run by `tests/run-all.sh`.

- [ ] **Step 1: Write failing `tests/antigravity/test_plugin.py`**

Pure stdlib `unittest` suite asserting:
- `ALLOWED_TOP_LEVEL_FIELDS = {"name", "displayName", "version", "description", "author", "homepage", "repository", "logo", "suggestedPrompts", "disabled"}`.
- `.antigravity-plugin/plugin.json` exists and parses as a JSON `dict`.
- All top-level keys are a subset of `ALLOWED_TOP_LEVEL_FIELDS` (no unknown keys).
- `name == "wiserkit"`, `displayName` non-empty string, `description` non-empty string, `version` matches `^\d+\.\d+\.\d+$`, `suggestedPrompts` is a list of 1 to 3 non-empty strings.
- No root `plugin.json`, no root `plugin.yaml`, and no root `hooks.json` in v1.
- Repo-root `skills/` contains `auto-fix-git-issue` and every directory with `SKILL.md` has non-empty `name` and `description` frontmatter.
- `.version-bump.json` lists both `{"path": ".hermes-plugin/plugin.yaml", "field": "version"}` and `{"path": ".antigravity-plugin/plugin.json", "field": "version"}`.
- `.antigravity-plugin/plugin.json` `version` equals `.hermes-plugin/plugin.yaml` `version`.

- [ ] **Step 2: Run `python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v` to verify failure**

Expected: FAIL because `.antigravity-plugin/plugin.json` does not exist and `.version-bump.json` does not track it.

- [ ] **Step 3: Create `.antigravity-plugin/plugin.json`, update `.version-bump.json`, and register suite in `tests/run-all.sh`**

- Write `.antigravity-plugin/plugin.json` with the exact JSON from the spec (`version: "0.1.0"`, `name: "wiserkit"`, `displayName: "WiserKit"`, `author: {"name": "LeapAide"}`, `repository: "https://github.com/lingyue-lab/wiserkit"`, 3 `suggestedPrompts`).
- Add `{ "path": ".antigravity-plugin/plugin.json", "field": "version" }` to `files` in `.version-bump.json`.
- Add `run_suite "antigravity-plugin" env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "$REPO_ROOT/tests/antigravity" -t "$REPO_ROOT/tests/antigravity" -p 'test_*.py' -v` to `tests/run-all.sh` and change `ALL TEST SUITES PASSED (10)` to `(11)`.

- [ ] **Step 4: Run verification**

Run: `python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v && scripts/bump-version.sh --check && scripts/bump-version.sh --audit`
Expected: PASS; both manifests in sync at `0.1.0`, audit clean.

- [ ] **Step 5: Commit Task 2**

```bash
git add .antigravity-plugin/plugin.json .version-bump.json tests/antigravity/test_plugin.py tests/run-all.sh
git commit -m "Add .antigravity-plugin manifest and offline plugin tests"
```

---

### Task 3: Neutralize `skills/auto-fix-git-issue/` and add bilingual `harness-adapters` reference

**Files:**
- Create: `skills/auto-fix-git-issue/references/harness-adapters.md`
- Create: `skills/auto-fix-git-issue/references/harness-adapters.zh-CN.md`
- Create: `skills/auto-fix-git-issue/references/harness-adapters.i18n.yaml`
- Modify: `skills/auto-fix-git-issue/SKILL.md`
- Modify: `skills/auto-fix-git-issue/SKILL.zh-CN.md`
- Modify: `skills/auto-fix-git-issue/SKILL.i18n.yaml`
- Modify: `skills/auto-fix-git-issue/references/subagent-dispatch.md`
- Modify: `skills/auto-fix-git-issue/references/subagent-dispatch.zh-CN.md`
- Modify: `skills/auto-fix-git-issue/references/subagent-dispatch.i18n.yaml`
- Modify: `skills/auto-fix-git-issue/references/isolated-worktree.md`
- Modify: `skills/auto-fix-git-issue/references/isolated-worktree.zh-CN.md`
- Modify: `skills/auto-fix-git-issue/references/isolated-worktree.i18n.yaml`
- Modify: `tests/auto-fix-git-issue/test-dispatch-reply-contract.sh`

**Interfaces:**
- Consumes: Spec adapter table for Hermes Agent and Google Antigravity.
- Produces:
  - `references/harness-adapters.md` (+ `.zh-CN.md` + `.i18n.yaml`) mapping `superpowers` check/install/load, `delegate_task` vs `invoke_subagent`, `clarify` vs `ask_question`, Resume, `live_transcript`, session DB/transcript, cwd persistence, and long-blocking rule.
  - Neutralized `SKILL.md`, `references/subagent-dispatch.md`, `references/isolated-worktree.md` (and twins) staying under 20,000 bytes and keeping the 3 `goal: |` blocks and 4-section `# Reply contract`.
  - Updated `tests/auto-fix-git-issue/test-dispatch-reply-contract.sh`.

- [ ] **Step 1: Read the Chinese twins (`SKILL.zh-CN.md`, `references/subagent-dispatch.zh-CN.md`, `references/isolated-worktree.zh-CN.md`) so edits preserve exact terminology and fenced code blocks**

- [ ] **Step 2: Update `tests/auto-fix-git-issue/test-dispatch-reply-contract.sh` first (TDD)**

- Keep all 3 `goal: |` block checks, 4-section reply contract checks, `long-blocking tasks` / `长时间阻塞任务`, `sleep N`, and `cd ... && sleep N ...` checks.
- Change the `SKILL.md` / `SKILL.zh-CN.md` assertions from literal `delegate_task` to neutralized wording (`delegated subagent` / `委派的子代理`).
- Add assertions that `skills/auto-fix-git-issue/references/harness-adapters.md` and `.zh-CN.md` exist and contain `delegate_task`, `invoke_subagent`, `clarify`, `ask_question`, and non-persistent `run_command` cwd guidance.

- [ ] **Step 3: Run `bash tests/auto-fix-git-issue/test-dispatch-reply-contract.sh` to verify failure**

Expected: FAIL because `harness-adapters.md` does not exist and `SKILL.md` still uses `delegate_task`.

- [ ] **Step 4: Create `references/harness-adapters.md` + `.zh-CN.md` and update `SKILL.md`, `references/subagent-dispatch.md`, `references/isolated-worktree.md` (both EN and ZH twins)**

- Keep prose unwrapped (one line per paragraph, list item, table row).
- Keep all fenced code blocks and machine literals byte-identical between EN and ZH twins.
- In `SKILL.md` / `SKILL.zh-CN.md`: replace `hermes plugins show/install` fenced blocks with neutral guidance linking to `./references/harness-adapters.md` (or `.zh-CN.md`), and replace `delegate_task` in the no-long-blocking rule with `delegated subagent` / `委派的子代理`.
- In `references/subagent-dispatch.md` / `.zh-CN.md`: keep the 3 `goal: |` blocks and 4-section `# Reply contract` intact; neutralize `clarify`, `state.db`, and clarify `live_transcript` is `null` on hosts like Antigravity. Link to `./harness-adapters.md` (or `.zh-CN.md`) under `## Dispatch`.
- In `references/isolated-worktree.md` / `.zh-CN.md`: cover both persistent cwd hosts (Hermes: pass `workdir=` or explicit `cd`) and non-persistent cwd-per-command hosts (Antigravity `run_command`: no `workdir=`, always `cd <worktree> && ...` or `-C <worktree>`).

- [ ] **Step 5: Regenerate `*.i18n.yaml` records**

```bash
python3 scripts/check_translation_pairing.py --write skills/auto-fix-git-issue/references/harness-adapters.md
python3 scripts/check_translation_pairing.py --write skills/auto-fix-git-issue/SKILL.md
python3 scripts/check_translation_pairing.py --write skills/auto-fix-git-issue/references/subagent-dispatch.md
python3 scripts/check_translation_pairing.py --write skills/auto-fix-git-issue/references/isolated-worktree.md
```

- [ ] **Step 6: Verify Task 3**

Run: `bash tests/auto-fix-git-issue/test-dispatch-reply-contract.sh && bash tests/skill-size/test-skill-size.sh && bash tests/i18n/test-check-translation-pairing.sh && wc -c skills/auto-fix-git-issue/SKILL.md skills/auto-fix-git-issue/SKILL.zh-CN.md`
Expected: PASS; both `SKILL.md` and `SKILL.zh-CN.md` strictly under 20,000 bytes.

- [ ] **Step 7: Commit Task 3**

```bash
git add skills/auto-fix-git-issue/ tests/auto-fix-git-issue/test-dispatch-reply-contract.sh
git commit -m "Neutralize auto-fix-git-issue for Hermes and Antigravity"
```

---

### Task 4: Add Antigravity documentation, update README/RELEASE-NOTES, and run full gate

**Files:**
- Create: `docs/antigravity-plugin.md`
- Create: `docs/antigravity-plugin.zh-CN.md`
- Create: `docs/antigravity-plugin.i18n.yaml`
- Modify: `README.md`
- Modify: `README.zh-CN.md`
- Modify: `README.i18n.yaml`
- Modify: `RELEASE-NOTES.md`
- Modify: `RELEASE-NOTES.zh-CN.md`
- Modify: `RELEASE-NOTES.i18n.yaml`

**Interfaces:**
- Consumes: Final `.antigravity-plugin/plugin.json`, `tests/antigravity/test_plugin.py`, and `skills/auto-fix-git-issue/references/harness-adapters.md`.
- Produces: Complete bilingual documentation passing all repository gates.

- [ ] **Step 1: Read `README.zh-CN.md` and `RELEASE-NOTES.zh-CN.md` to mirror structure and terminology**

- [ ] **Step 2: Create `docs/antigravity-plugin.md` and `.zh-CN.md` covering:**

- `.antigravity-plugin/plugin.json` layout and why there is no root `plugin.json`/`plugin.yaml` (protects Hermes).
- Why v1 ships no `hooks.json` (native progressive disclosure, reactive `invoke_subagent` without `live_transcripts_hint`, no subagent identity flag in hook stdin).
- Note that all 4 skills under `skills/` are discovered by Antigravity; only `auto-fix-git-issue` has been adapted in this change.
- Local validation (`agy plugin validate --strict` as optional real-runtime check, offline `tests/antigravity/` suite as required gate).
- Version synchronization via `.version-bump.json` and `scripts/bump-version.sh`.

- [ ] **Step 3: Update `README.md` / `README.zh-CN.md` and `RELEASE-NOTES.md` / `RELEASE-NOTES.zh-CN.md`**

- `README`: update intro, layout tree (include `.antigravity-plugin/`), development gates table (include `antigravity-plugin`), versioning note (`.hermes-plugin/plugin.yaml` + `.antigravity-plugin/plugin.json` kept in sync via `.version-bump.json`), and Harness support section linking to `docs/antigravity-plugin.md`.
- `RELEASE-NOTES`: add `Unreleased` bullet documenting `.antigravity-plugin/` packaging, JSON support in `bump-version.py`, and `auto-fix-git-issue` harness neutralization.

- [ ] **Step 4: Regenerate `*.i18n.yaml` records**

```bash
python3 scripts/check_translation_pairing.py --write docs/antigravity-plugin.md
python3 scripts/check_translation_pairing.py --write README.md
python3 scripts/check_translation_pairing.py --write RELEASE-NOTES.md
```

- [ ] **Step 5: Run the full repository gate**

Run: `bash tests/run-all.sh && scripts/bump-version.sh --check && scripts/bump-version.sh --audit`
Expected: `ALL TEST SUITES PASSED (11)`, version check in sync at `0.1.0`, audit clean.

- [ ] **Step 6: Commit Task 4**

```bash
git add docs/antigravity-plugin.md docs/antigravity-plugin.zh-CN.md docs/antigravity-plugin.i18n.yaml README.md README.zh-CN.md README.i18n.yaml RELEASE-NOTES.md RELEASE-NOTES.zh-CN.md RELEASE-NOTES.i18n.yaml
git commit -m "Document Antigravity plugin packaging and update release notes"
```
