#!/usr/bin/env bash
# Checks the subagent delegation guide's reply contract.
#
# A child's final message is the only channel back to the supervisor, and the
# supervisor parses it by heading. Every dispatch goal must therefore spell the
# contract out: exactly the four message-template sections, nothing outside
# them, written as the reply text rather than into a file. The message template
# the child reads before replying must carry the same contract.
#
# It also checks the supervisor-side dispatch stop rule: after a background
# dispatch the supervisor ends its turn immediately, never polls or reads the
# child's live transcript (including `delegate_task(action="list")` and a
# single `sleep N; tail ...`), overrides the host's live-transcript hints, and
# applies the rule to SDD reviewers as well as spec/plan dispatches, in both
# language twins.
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
assert_contains "$guide" 'Child result delivery' "the guide names the child result delivery section"
assert_contains "$guide" 'only after this turn ends and the supervisor is idle' "the guide states the idle-delivery timing"
assert_contains "$guide" 'do not read or poll `live_transcript`' "the guide forbids early transcript reads"
assert_contains "$guide" 'grep' "the guide names the forbidden transcript reads"
assert_contains "$guide" 'for debugging' "the guide allows post-result transcript debugging"
assert_contains "$guide" 'viewing those files is not work unrelated to the child' "the guide forbids reading child-generated files"
assert_contains "$guide" 'no information is lost' "the guide says stopping loses no information"
assert_contains "$guide" 'stopping here is safe' "the guide says stopping is safe"
assert_contains "$guide" 'the two legal actions above no longer restrict the supervisor' "the guide lifts the two-action rule after the result"
assert_contains "$guide" 'end the turn immediately' "the guide requires ending the turn when there is no independent work"
assert_contains "$guide" 'delegate_task(action="list")' "the guide forbids live child-list polling"
assert_contains "$guide" 'single `sleep N; tail ...`' "the guide forbids a single sleep-plus-tail poll"
assert_contains "$guide" 'SDD task reviewers' "the guide extends the stop rule to SDD reviewers"
assert_contains "$guide" 'live_transcripts_hint' "the guide overrides the host live-transcript hint"
assert_contains "$guide" 'overrides them' "the guide states the skill overrides host hints"
assert_contains "$guide" 'ending the turn to receive its result' "the guide gives the supervisor a stop line"
assert_contains "$skill" 'Stop observing the child after dispatch' "the skill hard rule forbids post-dispatch observation"
assert_contains "$skill" 'Covers SDD reviewers' "the skill hard rule covers SDD reviewers"
assert_contains "$skill" 'delegate_task(action="list")' "the skill hard rule forbids child-list polling"
assert_contains "$skill" 'Child result delivery' "the skill points to the guide's Child result delivery rule"
assert_contains "$guide_zh" 'child 结果返回' "the zh guide names the child result delivery section"
assert_contains "$guide_zh" 'supervisor 空闲后' "the zh guide states the idle-delivery timing"
assert_contains "$guide_zh" '禁止提前查看' "the zh guide forbids early transcript reads"
assert_contains "$guide_zh" '用于调试' "the zh guide allows post-result transcript debugging"
assert_contains "$guide_zh" '立即结束本轮 turn' "the zh guide requires ending the turn when there is no independent work"
assert_contains "$guide_zh" 'delegate_task(action="list")' "the zh guide forbids live child-list polling"
assert_contains "$guide_zh" 'sleep N; tail ...' "the zh guide forbids a single sleep-plus-tail poll"
assert_contains "$guide_zh" 'SDD task reviewer' "the zh guide extends the stop rule to SDD reviewers"
assert_contains "$guide_zh" 'live_transcripts_hint' "the zh guide overrides the host live-transcript hint"
assert_contains "$guide_zh" '宿主通用提示' "the zh guide states the skill overrides host hints"
assert_contains "$guide_zh" '查看这些文件都不算「与 child 无关」的工作' "the zh guide forbids reading child-generated files"
assert_contains "$guide_zh" '不会丢失任何信息' "the zh guide says stopping loses no information"
assert_contains "$guide_zh" '这里 stop 是安全的' "the zh guide says stopping is safe"
assert_contains "$guide_zh" '上述规则（两类合法动作）不再限制 supervisor' "the zh guide lifts the two-action rule after the result"
assert_contains "$skill_zh" 'dispatch 后停止观察 child' "the zh skill hard rule forbids post-dispatch observation"
assert_contains "$skill_zh" 'SDD reviewer' "the zh skill hard rule covers SDD reviewers"
assert_contains "$skill_zh" 'delegate_task(action="list")' "the zh skill hard rule forbids child-list polling"
assert_contains "$skill_zh" '停手规则' "the zh skill points to the delegation guide's stop rule"

if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES dispatch guide check(s) failed" >&2
  exit 1
fi
echo "PASS: every dispatch goal carries the reply contract; the supervisor turn rule is present"
