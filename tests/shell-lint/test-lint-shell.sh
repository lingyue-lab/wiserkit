#!/usr/bin/env bash
# Tests for scripts/lint-shell.sh using a temporary fixture and a fake
# shellcheck on PATH. No network access.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
LINTER="$REPO_ROOT/scripts/lint-shell.sh"
FAILURES=0
TEST_ROOT="$(mktemp -d)"
STATUS=0
OUT=""

cleanup() {
  rm -rf "$TEST_ROOT"
}
trap cleanup EXIT

pass() { echo "  [PASS] $1"; }
fail() {
  echo "  [FAIL] $1"
  FAILURES=$((FAILURES + 1))
}

assert_equals() {
  local actual="$1" expected="$2" description="$3"
  if [[ "$actual" == "$expected" ]]; then
    pass "$description"
  else
    fail "$description (expected: $expected, actual: $actual)"
  fi
}

assert_contains() {
  local haystack="$1" needle="$2" description="$3"
  if grep -Fq -- "$needle" <<<"$haystack"; then
    pass "$description"
  else
    fail "$description (expected to find: $needle)"
  fi
}

assert_not_contains() {
  local haystack="$1" needle="$2" description="$3"
  if grep -Fq -- "$needle" <<<"$haystack"; then
    fail "$description (did not expect: $needle)"
  else
    pass "$description"
  fi
}

FAKEBIN="$TEST_ROOT/bin"
LOG="$TEST_ROOT/shellcheck.log"
mkdir -p "$FAKEBIN"
cat >"$FAKEBIN/shellcheck" <<'EOF'
#!/usr/bin/env bash
{
  printf 'shellcheck:'
  for arg in "$@"; do
    printf ' <%s>' "$arg"
  done
  printf '\n'
} >>"$SHELL_LINT_TEST_LOG"
exit 0
EOF
chmod +x "$FAKEBIN/shellcheck"

make_fixture() {
  local fixture="$1"
  mkdir -p "$fixture/scripts" "$fixture/.git"
  cp "$LINTER" "$fixture/scripts/lint-shell.sh"
  cat >"$fixture/valid.sh" <<'EOF'
#!/usr/bin/env bash
echo valid
EOF
  cat >"$fixture/tool" <<'EOF'
#!/usr/bin/env bash
echo extensionless
EOF
  cat >"$fixture/README.md" <<'EOF'
# Fixture

```bash
echo "not a shell script"
```
EOF
  cat >"$fixture/script.py" <<'EOF'
print("not shell")
EOF
  cat >"$fixture/.git/ignored.sh" <<'EOF'
#!/usr/bin/env bash
echo ignored
EOF
  chmod +x "$fixture/valid.sh" "$fixture/tool" "$fixture/.git/ignored.sh"
}

run_lint() {
  local fixture="$1"
  shift
  STATUS=0
  OUT="$(cd "$fixture" && PATH="$FAKEBIN:$PATH" \
    SHELL_LINT_TEST_LOG="$LOG" bash "$fixture/scripts/lint-shell.sh" "$@" 2>&1)" \
    || STATUS=$?
}

echo "Shell lint script tests"
fixture="$TEST_ROOT/repo"
make_fixture "$fixture"

# --- default scan ---------------------------------------------------------
: >"$LOG"
run_lint "$fixture"
assert_equals "$STATUS" "0" "default scan exits 0"
assert_contains "$OUT" "Linting 3 shell files" "counts .sh, shebang files, and the linter"
assert_contains "$OUT" "PASS" "default scan reports PASS"
tool_log="$(cat "$LOG")"
assert_contains "$tool_log" "shellcheck:" "runs ShellCheck when available"
assert_contains "$tool_log" "<--severity=warning>" "uses warning severity"
assert_contains "$tool_log" "<--external-sources>" "follows sourced files"
assert_contains "$tool_log" "<--source-path=SCRIPTDIR>" "resolves sources per script"
assert_contains "$tool_log" "valid.sh>" "includes .sh files"
assert_contains "$tool_log" "tool>" "includes extensionless shebang files"
assert_not_contains "$tool_log" "README.md" "ignores Markdown"
assert_not_contains "$tool_log" "script.py" "ignores Python"
assert_not_contains "$tool_log" "ignored.sh" "prunes .git"

# --- explicit file mode ---------------------------------------------------
: >"$LOG"
run_lint "$fixture" "$fixture/valid.sh"
assert_equals "$STATUS" "0" "explicit file mode exits 0"
assert_contains "$OUT" "Linting 1 shell files" "explicit mode counts only requested files"
tool_log="$(cat "$LOG")"
assert_contains "$tool_log" "valid.sh>" "explicit mode includes the requested file"
assert_not_contains "$tool_log" "tool>" "explicit mode excludes other shell files"

# --- explicit non-shell input --------------------------------------------
run_lint "$fixture" "$fixture/README.md"
assert_equals "$STATUS" "0" "non-shell explicit input exits 0"
assert_contains "$OUT" "No shell files found." "non-shell explicit input reports an empty set"

# --- missing ShellCheck ---------------------------------------------------
SYSTEM_BIN="$TEST_ROOT/system-bin"
mkdir -p "$SYSTEM_BIN"
for tool in bash dirname find sed; do
  ln -s "$(command -v "$tool")" "$SYSTEM_BIN/$tool"
done
STATUS=0
OUT="$(cd "$fixture" && PATH="$SYSTEM_BIN" bash "$fixture/scripts/lint-shell.sh" 2>&1)" \
  || STATUS=$?
assert_equals "$STATUS" "0" "missing ShellCheck still exits 0"
assert_contains "$OUT" "shellcheck not installed" "missing ShellCheck warns"
assert_contains "$OUT" "PASS" "missing ShellCheck still runs syntax checks"

# --- syntax failure -------------------------------------------------------
cat >"$fixture/broken.sh" <<'EOF'
#!/usr/bin/env bash
if then
EOF
chmod +x "$fixture/broken.sh"
run_lint "$fixture"
if ((STATUS != 0)); then
  pass "a bash -n failure fails the run"
else
  fail "a bash -n failure fails the run"
fi

echo
if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES assertion(s) failed"
  exit 1
fi
echo "PASS: lint-shell"
