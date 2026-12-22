#!/usr/bin/env bash
# Unified offline gate for the wiserkit repository.
#
# The runner keeps going after a failing suite so one invocation reports every
# problem, then exits non-zero if anything failed.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
FAILURES=0

run_suite() {
  local name="$1"
  shift
  echo ""
  echo "=== $name ==="
  if "$@"; then
    echo "PASS: $name"
  else
    echo "FAIL: $name" >&2
    FAILURES=$((FAILURES + 1))
  fi
}

run_suite "skill-layout" bash "$REPO_ROOT/tests/skill-layout/test-no-dev-files-in-skills.sh"
run_suite "i18n-pairing" bash "$REPO_ROOT/tests/i18n/test-check-translation-pairing.sh"
run_suite "skill-size" bash "$REPO_ROOT/tests/skill-size/test-skill-size.sh"
run_suite "shell-lint" bash "$REPO_ROOT/tests/shell-lint/test-lint-shell.sh"
run_suite "version-bump" bash "$REPO_ROOT/tests/version-bump/test-bump-version.sh"
run_suite "hermes-plugin" env PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover \
  -s "$REPO_ROOT/tests/hermes" \
  -t "$REPO_ROOT/tests/hermes" \
  -p 'test_*.py' -v
run_suite "antigravity-plugin" env PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover \
  -s "$REPO_ROOT/tests/antigravity" \
  -t "$REPO_ROOT/tests/antigravity" \
  -p 'test_*.py' -v
run_suite "upload-messages" bash "$REPO_ROOT/tests/auto-fix-git-issue/test-upload-messages.sh"
run_suite "dispatch-reply-contract" bash "$REPO_ROOT/tests/auto-fix-git-issue/test-dispatch-reply-contract.sh"
run_suite "summary-language" bash "$REPO_ROOT/tests/auto-fix-git-issue/test-summary-language.sh"
run_suite "shell-lint-repo" bash "$REPO_ROOT/scripts/lint-shell.sh"

echo ""
if ((FAILURES > 0)); then
  echo "$FAILURES test suite(s) failed" >&2
  exit 1
fi
echo "ALL TEST SUITES PASSED (11)"
