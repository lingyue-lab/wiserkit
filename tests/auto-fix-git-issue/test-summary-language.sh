#!/usr/bin/env bash
# Checks that the three checkpoint summary prompts require the summary to use
# the same language as the Issue text, in both language twins.
#
# The summaries are posted as Issue/PR comments and read by the Issue author,
# so a prompt that leaves the language open can produce an English summary
# under a Chinese Issue.
#
# Usage: tests/auto-fix-git-issue/test-summary-language.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SKILL_DIR="$REPO_ROOT/skills/auto-fix-git-issue"

FAILURES=0

pass() { echo "  [PASS] $1"; }
fail() {
  echo "  [FAIL] $1"
  FAILURES=$((FAILURES + 1))
}

for name in brainstorming-summarize-prompt plan-summarize-prompt whole-summarize-prompt; do
  en="$SKILL_DIR/$name.md"
  zh="$SKILL_DIR/$name.zh-CN.md"
  if [[ ! -f "$en" || ! -f "$zh" ]]; then
    fail "$name: missing prompt or Chinese twin"
    continue
  fi
  if grep -Fq 'must be written in the same language as the Issue text' "$en"; then
    pass "$name.md: requires the summary language to match the Issue"
  else
    fail "$name.md: missing the summary language rule"
  fi
  if grep -Fq '语言必须与 Issue 原文一致' "$zh"; then
    pass "$name.zh-CN.md: requires the summary language to match the Issue"
  else
    fail "$name.zh-CN.md: missing the summary language rule"
  fi
done

if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES summary language check(s) failed" >&2
  exit 1
fi
echo "PASS: all three checkpoint summary prompts require the Issue's language in both twins"
