#!/usr/bin/env bash
# Checks the subagent delegation guide's reply contract.
#
# A child's final message is the only channel back to the supervisor, and the
# supervisor parses it by heading. Every dispatch goal must therefore spell the
# contract out: exactly the four message-template sections, nothing outside
# them, written as the reply text rather than into a file. The message template
# the child reads before replying must carry the same contract.
#
# It also checks the supervisor-side dispatch rule: the supervisor ends its
# turn immediately after a background dispatch and never polls or reads the
# child's live transcript, in both language twins.
#
# Usage: tests/auto-fix-git-issue/test-dispatch-reply-contract.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
GUIDE="$REPO_ROOT/skills/auto-fix-git-issue/references/subagent-dispatch.md"

FAILURES=0
TEST_ROOT=""

cleanup() {
  [[ -n "$TEST_ROOT" && -d "$TEST_ROOT" ]] && rm -rf "$TEST_ROOT"
  return 0
}
trap cleanup EXIT

pass() { echo "  [PASS] $1"; }
fail() {
  echo "  [FAIL] $1"
  FAILURES=$((FAILURES + 1))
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

assert_contains_ci() {
  local haystack="$1" needle="$2" description="$3"
  if grep -Fqi -- "$needle" <<<"$haystack"; then
    pass "$description"
  else
    fail "$description"
    echo "    expected to find: $needle"
  fi
}

if [[ ! -f "$GUIDE" ]]; then
  echo "FAIL: missing guide: ${GUIDE#"$REPO_ROOT"/}" >&2
  exit 1
fi

TEST_ROOT="$(mktemp -d)"

# Split the guide into its dispatch goals: a goal starts at a `goal: |` line
# and ends at the next line that starts in column 0 (the `context: |` block).
GOAL_COUNT="$(awk -v out="$TEST_ROOT" '
  /^goal: \|$/ { n++; file = out "/goal-" n ".txt"; in_goal = 1; next }
  in_goal && /^[^[:space:]]/ { in_goal = 0 }
  in_goal { printf("%s\n", $0) >> file }
  END { print n + 0 }
' "$GUIDE")"

if [[ "$GOAL_COUNT" != "3" ]]; then
  echo "FAIL: expected 3 dispatch goals in ${GUIDE#"$REPO_ROOT"/}, found $GOAL_COUNT" >&2
  exit 1
fi

for goal in "$TEST_ROOT"/goal-*.txt; do
  name="$(basename "$goal")"
  body="$(cat "$goal")"
  assert_contains "$body" "# Reply contract" "$name: carries the reply contract section"
  assert_contains "$body" "## Kind" "$name: names the Kind section"
  assert_contains "$body" "## Gate" "$name: names the Gate section"
  assert_contains "$body" "## Supplement" "$name: names the Supplement section"
  assert_contains "$body" "## Handoff Path" "$name: names the Handoff Path section"
  assert_contains "$body" "four sections" "$name: counts the four reply sections"
  assert_contains "$body" "nothing outside them" "$name: forbids content outside the four sections"
  assert_contains "$body" "reply text" "$name: says the reply is the reply text"
  assert_contains "$body" "not into a file" "$name: forbids writing the reply to a file"
  assert_contains_ci "$body" "no other heading" "$name: forbids any other heading"
done

guide="$(cat "$GUIDE")"
assert_contains "$guide" "Reply contract: your final reply contains ONLY the four sections above" "the message template states the reply contract"
assert_contains "$guide" "## Supplement" "the message template carries the Supplement section"

skill="$(cat "$REPO_ROOT/skills/auto-fix-git-issue/SKILL.md")"
skill_zh="$(cat "$REPO_ROOT/skills/auto-fix-git-issue/SKILL.zh-CN.md")"
guide_zh="$(cat "$REPO_ROOT/skills/auto-fix-git-issue/references/subagent-dispatch.zh-CN.md")"
assert_contains "$guide" 'Every background dispatch' "the guide requires ending the turn after a background dispatch"
assert_contains "$guide" 'After the dispatch call: STOP' "the guide marks the post-dispatch stop"
assert_contains "$guide" 'no tool calls' "the guide requires a tool-call-free final message"
assert_contains "$guide" 'grep' "the guide names the forbidden transcript reads"
assert_contains "$guide" 'not for the supervisor' "the guide assigns the transcript hint to the child"
assert_contains "$guide" 'bypasses the gate protocol' "the guide states the polling consequence"
assert_contains "$skill" 'End the turn after a background dispatch' "the skill hard rule requires ending the turn after a background dispatch"
assert_contains "$skill" 'no tool calls after the dispatch returns' "the skill hard rule forbids tools after dispatch"
assert_contains "$skill" 'do not poll or read `live_transcript`' "the skill hard rule forbids polling live transcripts"
assert_contains "$guide_zh" '派发后：STOP' "the zh guide marks the post-dispatch stop"
assert_contains "$guide_zh" '不要等待、轮询' "the zh guide forbids polling"
assert_contains "$guide_zh" '不要因为自己监控了而重派' "the zh guide forbids monitoring-driven re-dispatch"
assert_contains "$guide_zh" '每次后台委派（Initial 与 Resume）后立即结束本轮 turn' "the zh guide requires ending the turn after a background dispatch"
assert_contains "$skill_zh" '派发后台 child 后立即结束本轮 turn' "the zh skill hard rule requires ending the turn after a background dispatch"
assert_contains "$skill_zh" '不再发起任何 tool call' "the zh skill hard rule forbids tools after dispatch"

if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES dispatch guide check(s) failed" >&2
  exit 1
fi
echo "PASS: every dispatch goal carries the reply contract; the supervisor turn rule is present"
