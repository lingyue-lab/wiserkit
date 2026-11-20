#!/usr/bin/env bash
# Unit tests for skills/auto-fix-git-issue/scripts/upload_messages using a
# PATH-shielded fake gh that records argv and the posted body.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
UPLOAD="$REPO_ROOT/skills/auto-fix-git-issue/scripts/upload_messages"

FAILURES=0
TEST_ROOT=""
GH_LOG=""
STATUS=0
OUT=""

pass() { echo "  [PASS] $1"; }
fail() {
  echo "  [FAIL] $1"
  FAILURES=$((FAILURES + 1))
}

assert_equals() {
  local actual="$1" expected="$2" description="$3"
  if [[ "$actual" == "$expected" ]]; then pass "$description"; else
    fail "$description"
    echo "    expected: $expected"
    echo "    actual:   $actual"
  fi
}

assert_contains() {
  local haystack="$1" needle="$2" description="$3"
  if grep -Fq -- "$needle" <<<"$haystack"; then
    pass "$description"
  else
    fail "$description"
    echo "    expected to find: $needle"
  fi
}

assert_not_contains() {
  local haystack="$1" needle="$2" description="$3"
  if grep -Fq -- "$needle" <<<"$haystack"; then
    fail "$description"
    echo "    did not expect to find: $needle"
  else
    pass "$description"
  fi
}

cleanup() {
  [[ -n "$TEST_ROOT" && -d "$TEST_ROOT" ]] && rm -rf "$TEST_ROOT"
  return 0
}

write_fake_gh() {
  local bin_dir="$1"
  mkdir -p "$bin_dir"
  cat >"$bin_dir/gh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
echo "ARGS: $*" >>"$GH_LOG"
if [[ "${FAKE_GH_FAIL:-0}" == "1" ]]; then
  echo "fake gh failure" >&2
  exit 1
fi
bodyfile=""
prev=""
for arg in "$@"; do
  if [[ "$prev" == "--body-file" ]]; then
    bodyfile="$arg"
  fi
  prev="$arg"
done
if [[ -n "$bodyfile" && -f "$bodyfile" ]]; then
  { echo "BODY-BEGIN"; cat "$bodyfile"; echo "BODY-END"; } >>"$GH_LOG"
fi
echo "https://github.com/example/demo/issues/1#issuecomment-1"
EOF
  chmod +x "$bin_dir/gh"
}

run_upload() {
  STATUS=0
  OUT="$("$UPLOAD" "$@" 2>&1)" || STATUS=$?
}

main() {
  echo "=== Test: upload_messages ==="
  TEST_ROOT="$(mktemp -d)"
  trap cleanup EXIT

  local fake_bin="$TEST_ROOT/bin"
  GH_LOG="$TEST_ROOT/gh.log"
  export GH_LOG
  write_fake_gh "$fake_bin"
  export PATH="$fake_bin:$PATH"

  local issue_url="https://github.com/example/demo/issues/7"
  local pr_url="https://github.com/example/demo/pull/9"

  # --- usage errors --------------------------------------------------------
  run_upload
  assert_equals "$STATUS" "2" "no arguments exits 2"

  run_upload --help
  assert_equals "$STATUS" "0" "--help exits 0"
  assert_contains "$OUT" "Usage:" "--help prints usage"
  assert_contains "$OUT" "--event" "--help documents --event"

  run_upload --issue "$issue_url" "summary text"
  assert_equals "$STATUS" "2" "missing --event exits 2"
  assert_contains "$OUT" "--event is required" "missing --event explains why"

  run_upload --event nope --issue "$issue_url" "summary text"
  assert_equals "$STATUS" "2" "unknown event exits 2"
  assert_contains "$OUT" "unknown event" "unknown event explains why"

  run_upload --event plan_done "summary text"
  assert_equals "$STATUS" "2" "missing target exits 2"

  run_upload --event plan_done --issue "$issue_url" --pr "$pr_url" "summary text"
  assert_equals "$STATUS" "2" "both targets exit 2"

  run_upload --event brainstorming_done --pr "$pr_url" "summary text"
  assert_equals "$STATUS" "2" "brainstorming_done event rejects a PR target"
  assert_contains "$OUT" "event brainstorming_done targets an Issue" \
    "brainstorming_done target mismatch explains why"

  run_upload --event plan_done --pr "$pr_url" "summary text"
  assert_equals "$STATUS" "2" "plan_done event rejects a PR target"
  assert_contains "$OUT" "event plan_done targets an Issue" \
    "plan_done target mismatch explains why"

  run_upload --event whole_done --issue "$issue_url" "summary text"
  assert_equals "$STATUS" "2" "whole_done event rejects an Issue target"
  assert_contains "$OUT" "event whole_done targets a PR" \
    "whole_done target mismatch explains why"

  run_upload --event triage --pr "$pr_url" "ruling text"
  assert_equals "$STATUS" "2" "triage event rejects a PR target"
  assert_contains "$OUT" "event triage targets an Issue" \
    "triage target mismatch explains why"

  run_upload --event plan_done --issue "$issue_url"
  assert_equals "$STATUS" "2" "missing summary exits 2"

  run_upload --event plan_done --issue "$issue_url" "one" "two"
  assert_equals "$STATUS" "2" "multiple summary arguments exit 2"

  run_upload --event plan_done --pr --not-a-target "summary text"
  assert_equals "$STATUS" "2" "option-like target exits 2"

  run_upload --event plan_done --issue "$issue_url" "$TEST_ROOT"
  assert_equals "$STATUS" "2" "directory summary exits 2"

  run_upload --event plan_done --stage plan --issue "$issue_url" "summary text"
  assert_equals "$STATUS" "2" "--event and --stage are mutually exclusive"
  assert_contains "$OUT" "give either --event or --stage" \
    "conflicting flags explain why"

  # --- successful posts ----------------------------------------------------
  : >"$GH_LOG"
  run_upload --event brainstorming_done --issue "$issue_url" "Spec summary text"
  assert_equals "$STATUS" "0" "literal summary posts to an Issue"
  local log
  log="$(cat "$GH_LOG")"
  assert_contains "$log" "ARGS: issue comment $issue_url --body-file" \
    "issue target and body file reach gh"
  assert_contains "$log" "<!-- auto-fix-git-issue stage=brainstorming -->" \
    "hidden stage marker is posted"
  assert_contains "$log" "## Brainstorming Summary" \
    "visible brainstorming heading is posted"
  assert_contains "$log" "Spec summary text" "summary body is posted"
  assert_contains "$OUT" "POSTED:" "success prints POSTED"

  echo "Plan summary text" >"$TEST_ROOT/plan.md"
  : >"$GH_LOG"
  run_upload --event plan_done --issue "$issue_url" "$TEST_ROOT/plan.md"
  assert_equals "$STATUS" "0" "file summary posts to an Issue"
  log="$(cat "$GH_LOG")"
  assert_contains "$log" "ARGS: issue comment $issue_url --body-file" \
    "issue target and body file reach gh"
  assert_contains "$log" "<!-- auto-fix-git-issue stage=plan -->" \
    "plan stage marker is posted"
  assert_contains "$log" "## Plan Summary" \
    "visible plan heading is posted"
  assert_contains "$log" "Plan summary text" "file summary body is posted"

  : >"$GH_LOG"
  STATUS=0
  OUT="$(printf 'Delivery summary text\n' | "$UPLOAD" --event whole_done --pr "$pr_url" - 2>&1)" || STATUS=$?
  assert_equals "$STATUS" "0" "stdin summary posts to a PR"
  log="$(cat "$GH_LOG")"
  assert_contains "$log" "<!-- auto-fix-git-issue stage=whole -->" \
    "whole stage marker is posted"
  assert_contains "$log" "## Delivery Summary" \
    "visible delivery heading is posted"
  assert_contains "$log" "Delivery summary text" "stdin summary body is posted"

  : >"$GH_LOG"
  run_upload --event triage --issue "$issue_url" \
    "Ruling: use the plan as written — the Issue says so"
  assert_equals "$STATUS" "0" "triage ruling posts to an Issue"
  log="$(cat "$GH_LOG")"
  assert_contains "$log" "<!-- auto-fix-git-issue stage=triage -->" \
    "triage marker is posted"
  assert_contains "$log" "## Triage Ruling" \
    "visible triage heading is posted"
  assert_contains "$log" "Ruling: use the plan as written" "ruling body is posted"

  : >"$GH_LOG"
  run_upload --stage plan --issue "$issue_url" "Legacy plan summary"
  assert_equals "$STATUS" "0" "legacy --stage alias still posts"
  log="$(cat "$GH_LOG")"
  assert_contains "$log" "<!-- auto-fix-git-issue stage=plan -->" \
    "legacy alias keeps the stage marker"
  assert_contains "$log" "## Plan Summary" \
    "legacy alias keeps the label"

  : >"$GH_LOG"
  run_upload --event whole_done --pr "$pr_url" -- "- leading dash summary"
  assert_equals "$STATUS" "0" "literal summary after -- posts"
  assert_contains "$(cat "$GH_LOG")" "- leading dash summary" \
    "literal summary after -- is posted verbatim"

  # --- empty inputs ---------------------------------------------------------
  STATUS=0
  OUT="$(printf '' | "$UPLOAD" --event plan_done --issue "$issue_url" - 2>&1)" || STATUS=$?
  assert_equals "$STATUS" "2" "empty stdin exits 2"
  assert_contains "$OUT" "summary is empty" "empty stdin explains why"

  : >"$TEST_ROOT/empty.md"
  run_upload --event plan_done --issue "$issue_url" "$TEST_ROOT/empty.md"
  assert_equals "$STATUS" "2" "empty file exits 2"

  # --- failures -------------------------------------------------------------
  : >"$GH_LOG"
  export FAKE_GH_FAIL=1
  run_upload --event whole_done --pr "$pr_url" "Delivery summary text"
  unset FAKE_GH_FAIL
  assert_equals "$STATUS" "1" "gh failure exits 1"
  assert_contains "$OUT" "gh pr comment failed: fake gh failure" \
    "gh failure is reported"

  : >"$GH_LOG"
  run_upload --event brainstorming_done --issue "$issue_url" \
    "token=abcdefghijklmnopqrstuvwx"
  assert_equals "$STATUS" "3" "secret-like summary exits 3"
  assert_not_contains "$(cat "$GH_LOG")" "ARGS:" "blocked summary never reaches gh"
  assert_contains "$OUT" "BLOCKED:" "blocked summary is reported"

  echo
  if ((FAILURES > 0)); then
    echo "FAIL: $FAILURES assertion(s) failed"
    exit 1
  fi
  echo "PASS: upload_messages"
}

main "$@"
