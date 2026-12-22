#!/usr/bin/env bash
# Checks the subagent delegation guide's reply contract.
#
# A child's final message is the only channel back to the supervisor, and the
# supervisor parses it by heading. Every dispatch goal must therefore spell the
# contract out: exactly the four message-template sections, nothing outside
# them, written as the reply text rather than into a file. The message template
# the child reads before replying must carry the same contract.
#
# It also checks the supervisor-side no-long-blocking rule: repeated actions
# to confirm a condition and a single action containing `sleep N` run only in
# a delegated subagent, in both language twins, and that the harness adapter
# guide maps both Hermes (`delegate_task`) and Antigravity (`invoke_subagent`).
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
assert_contains "$skill" 'long-blocking tasks' "the skill forbids long-blocking supervisor work"
assert_contains "$skill" 'delegated subagent' "the skill routes long-blocking work to a delegated subagent"
assert_contains "$skill" '`sleep N`' "the skill requires sleep between repeated child actions"
assert_contains "$skill" '`cd ... && sleep N ...`' "the skill names an embedded sleep action"
assert_contains "$skill_zh" '长时间阻塞任务' "the zh skill forbids long-blocking supervisor work"
assert_contains "$skill_zh" '委派的子代理' "the zh skill routes long-blocking work to a delegated subagent"
assert_contains "$skill_zh" '`sleep N`' "the zh skill requires sleep between repeated child actions"
assert_contains "$skill_zh" '`cd ... && sleep N ...`' "the zh skill names an embedded sleep action"

ADAPTERS="$REPO_ROOT/skills/auto-fix-git-issue/references/harness-adapters.md"
ADAPTERS_ZH="$REPO_ROOT/skills/auto-fix-git-issue/references/harness-adapters.zh-CN.md"
for adapters_path in "$ADAPTERS" "$ADAPTERS_ZH"; do
  if [[ ! -f "$adapters_path" ]]; then
    fail "missing adapter guide: ${adapters_path#"$REPO_ROOT"/}"
    continue
  fi
  adapters="$(cat "$adapters_path")"
  label="${adapters_path#"$REPO_ROOT"/}"
  assert_contains "$adapters" 'delegate_task' "$label: maps Hermes delegate_task"
  assert_contains "$adapters" 'invoke_subagent' "$label: maps Antigravity invoke_subagent"
  assert_contains "$adapters" 'clarify' "$label: maps Hermes clarify"
  assert_contains "$adapters" 'ask_question' "$label: maps Antigravity ask_question"
  assert_contains "$adapters" 'run_command' "$label: documents Antigravity run_command cwd behavior"
done

if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES dispatch guide check(s) failed" >&2
  exit 1
fi
echo "PASS: every dispatch goal carries the reply contract; the no-long-blocking rule is present"
