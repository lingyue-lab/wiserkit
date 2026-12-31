---
name: auto-fix-git-issue-grill
description: Use when driving a GitHub/Gitea Issue (URL or text) to a PR unattended using mattpocock/skills (grill-with-docs, to-spec, to-tickets, implement-spec, tdd, code-review, pr); asks the human only for incomplete Issues, material gaps, repo rule blocks, or missing base branches.
---

# auto-fix-git-issue-grill

[中文](SKILL.zh-CN.md)

Unattended Issue-to-PR pipeline built on [mattpocock/skills](https://github.com/mattpocock/skills). You act as the supervisor and stand in as the human partner for routine decisions so the pipeline runs end to end without pausing for menus or confirmations.

**Composed reuse:** Load native `mattpocock-skills` skills by name/path per [harness adapters](./references/harness-adapters.md). Never copy, patch, or vendor their text.

**Local file mode:** Specs and tickets live inside `<worktree>/.scratch/<slug>/` rather than on the real issue tracker. You do not need `/setup-matt-pocock-skills` in the target repo.

## Pipeline

```text
1. Preflight        check mattpocock-skills + target-repo rules + Issue readiness
2. Worktree         create isolated .worktrees/<branch> (exclude .worktrees & .scratch)
3. Grill & Spec     grilling + domain-modeling -> to-spec -> .scratch/<slug>/spec.md
4. Tickets          to-tickets -> .scratch/<slug>/issues/<NN>-<slug>.md
5. Implement        implement-spec (per-ticket subagents + tdd) -> two-axis code-review -> fix wave
6. PR Delivery      derive base branch -> push -> open PR shaped by pr skill (+ optional comment sync)
```

### 1. Preflight

Check that `mattpocock-skills` provides `grilling`, `domain-modeling`, `to-spec`, `to-tickets`, `implement-spec`, `tdd`, `code-review`, and `pr` (see [harness adapters](./references/harness-adapters.md)). If any is missing, stop and guide the user to install or enable it.

Read the target repository's `AGENTS.md`, `CONTRIBUTING.md`, and PR template. Rules requiring human review before submission, a human-written PR summary, or forbidding agent-submitted PRs are hard constraints: stop and ask the human before running the pipeline or creating a PR.

Check the Issue across five readiness dimensions:

| Dimension | Pass when |
|---|---|
| **Target** | Names a concrete change (what to build, fix, or change), not a vague theme |
| **Intent** | States why, or makes the problem/need obvious from the title and body |
| **Acceptance** | Observable success criteria, repro steps, or expected behavior; obvious edge cases are derivable |
| **Constraints** | Hard limits are stated or derivable from the repo; equivalent route choices are not gaps |
| **Scope** | One focused change (or cleanly split single-responsibility sub-items) |

If any dimension fails, stop and ask the human to fill the exact gaps before creating a worktree or starting grilling. Never fill missing facts by guessing.

### 2. Isolated worktree

Every pipeline runs in its own linked worktree; the main checkout (`<repo>`) stays untouched on its original branch.

1. Derive a unique branch name following the target repo's convention (or a concise descriptive name). It must not already exist locally or remotely. If it cannot be derived or already exists, stop and ask the human.
2. Ignore `.worktrees/` and `.scratch/` without modifying tracked files:

```bash
git check-ignore -q .worktrees/ || printf '.worktrees\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
git check-ignore -q .scratch/ || printf '.scratch\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
git check-ignore -q .leap-aide/ || printf '.leap-aide\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
```

3. Create the worktree:

```bash
git worktree add -b <branch> .worktrees/<branch>
```

4. If creation fails, stop and ask the human with the exact error and intended path. Do not work in place without explicit human authorization.
5. Choose a short `<slug>` (for example `issue-42` or a kebab-case summary) and use `<worktree>/.scratch/<slug>/` for local pipeline artifacts.

### 3. Grill & Spec (unattended)

Keep steps 3 and 4 in one unbroken context window (matching `ask-matt`) so grilling, spec, and tickets share the same reasoning.

Inside `<worktree>`, load and run `grilling` and `domain-modeling` (the two primitives behind `grill-with-docs`), then `to-spec`.

- **Unattended adjudication:** Answer every frontier question, domain-modeling challenge, and testing-seam confirmation strictly from the Issue, codebase, repo docs (`AGENTS.md`, `GLOSSARY.md`, `docs/adr/`), and prior rulings. Record non-obvious rulings as `Ruling: <decision> — <why>` in `<repo>/.leap-aide/auto-fix-git-issue-grill/decisions.md`.
- **Domain docs:** Let `domain-modeling` lazily create or update `GLOSSARY.md` and `docs/adr/` inside `<worktree>` when terms or hard-to-reverse decisions crystallize. Keep `GLOSSARY.md` free of implementation details.
- **Local override for `to-spec`:** Write the spec to `<worktree>/.scratch/<slug>/spec.md`. Do not publish the spec to the issue tracker or apply `ready-for-agent`. Skip any `/setup-matt-pocock-skills` prompt.
- **Material gap:** If a decision genuinely requires human judgment that the Issue and codebase cannot supply, pause and ask the human a single focused question, record the answer as a ruling, and resume.

### 4. Tickets (unattended)

In the same context window, load and run `to-tickets` against `<worktree>/.scratch/<slug>/spec.md`.

- **Local override:** Skip `/setup-matt-pocock-skills` and the interactive user-quiz pause (adjudicate slice granularity and blocking edges yourself unless a genuine material gap exists).
- **Output:** Write one tracer-bullet ticket file per slice under `<worktree>/.scratch/<slug>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order with explicit `**Blocked by:**` edges, matching `to-tickets`'s local ticket template.
- Keep `.scratch/` untracked and uncommitted.

### 5. Implement & Review

Load and run `implement-spec` inside `<worktree>`, supplying `<worktree>/.scratch/<slug>/spec.md` as the spec and `<worktree>/.scratch/<slug>/issues/` as the ticket task graph (skip `/setup-matt-pocock-skills`).

- Use `<branch>` as the integration branch.
- Run each ready frontier ticket in a fresh implementer subagent driving `tdd`, merging completed tickets onto `<branch>` with a merger subagent.
- After all tickets merge, run two-axis `code-review` (Standards + Spec) on `<branch>` against its base, then fix raised issues in one fresh implementer subagent and re-verify tests.
- **Pipeline overrides for `implement-spec`:**
  - Skip step 3's early draft PR; create the PR in step 6 after `code-review` and fixes finish.
  - Per-ticket subagent worktrees may be cleaned up only after merging into `<branch>`; keep the main pipeline `<worktree>` and `<worktree>/.scratch/<slug>/` for audit.
- **Supervisor anti-blocking rule:** Never run repeated polling loops or `sleep N` on the supervisor; only a delegated subagent may run long-blocking checks. On harnesses with non-persistent shells, prefix commands with `cd <worktree> && ...` or pass `-C <worktree>`.
- If a subagent hits a genuine material gap or unresolvable blocker, pause and ask the human before continuing.

### 6. PR Delivery

1. Confirm inside `<worktree>` that all intended changes (including any `GLOSSARY.md` / `docs/adr/` updates from `domain-modeling`) are committed on `<branch>` and no `.scratch/` or `.worktrees/` files are staged or committed.
2. Derive the base branch from the Issue, spec, upstream, or repo docs (`AGENTS.md`, `CONTRIBUTING.md`, PR template). If it cannot be determined, stop and ask the human; never silently substitute the repository default branch.
3. Push `<branch>` and open the PR (`gh pr create` for GitHub; `gt` or the configured CLI for Gitea).
4. Load `pr` and shape the PR body (`Summary`, `Evidence`, `Merge Danger`), including the test results and a concise summary of the two-axis `code-review` outcome.
5. **Optional comment sync:** If an Issue/PR URL and CLI (`gh`/`gt`) are available, post concise rulings or summaries via `bash scripts/upload_messages` from this skill directory (add `--type gitea` for Gitea; GitHub is default):

```bash
bash scripts/upload_messages --event triage --issue <issue-url> "Ruling: <decision> — <why>"
bash scripts/upload_messages --event brainstorming_done --issue <issue-url> <spec-summary-file>
bash scripts/upload_messages --event plan_done --issue <issue-url> <tickets-summary-file>
bash scripts/upload_messages --event whole_done --pr <pr-url> <delivery-summary-file>
```

Keep synced comments short (summaries or rulings only; never paste full specs, tickets, raw transcripts, diffs, test logs, local absolute paths, or secrets). If there is no URL, CLI is unavailable, or upload fails, treat that upload as "not synced" and continue without blocking.

## When to pause and ask the human

| Condition | Action |
|---|---|
| Missing `mattpocock-skills` skill | Stop and tell the user which skill/plugin to install or enable |
| Target-repo rules block automated PRs | Stop and ask before running or opening a PR |
| Issue fails any of the 5 readiness dimensions | Stop and list the exact missing dimensions |
| Material gap during grilling, spec, tickets, or implementation | Ask one focused question, record the answer as a Ruling, resume |
| Worktree creation or branch derivation fails | Stop with the exact error and intended path |
| PR base branch cannot be derived | Ask for the base branch before pushing/opening the PR |

Everything else is adjudicated automatically using only the Issue, codebase, repo docs, and prior rulings.

## After compaction

Recover from local files in this order:

1. Locate `<worktree>` via `git worktree list` matching `<branch>`.
2. Read `<repo>/.leap-aide/auto-fix-git-issue-grill/decisions.md` for prior rulings.
3. Read `<worktree>/.scratch/<slug>/spec.md` and `<worktree>/.scratch/<slug>/issues/` to see completed vs remaining tickets.
4. Check `git -C <worktree> log --oneline -n 20` and `git -C <worktree> status` to confirm branch progress.

## Hard rules

1. **Stay in `<worktree>`:** Never modify the main checkout's working tree or branch.
2. **Retain audit artifacts:** Never delete the main pipeline `<worktree>` or `<worktree>/.scratch/<slug>/`.
3. **Never bypass `upload_messages`:** Use `bash scripts/upload_messages` when posting sync comments so event markers and secret checks stay intact.
4. **Keep `.scratch/` and `.worktrees/` out of git:** Exclude them via `.git/info/exclude` and verify before opening the PR.
5. **No guessing on material gaps:** Escalate genuine ambiguities and repo-rule conflicts instead of forcing delivery.
