#!/usr/bin/env bash
# Tests for scripts/bump-version.py using a temporary fixture repository.
# No network access and no jq/yq dependency.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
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

make_repo() {
  local repo="$1"
  mkdir -p "$repo/scripts" "$repo/.hermes-plugin"
  cp "$REPO_ROOT/scripts/bump-version.py" "$repo/scripts/"
  cp "$REPO_ROOT/scripts/bump-version.sh" "$repo/scripts/"
  cat >"$repo/.version-bump.json" <<'JSON'
{
  "files": [
    { "path": ".hermes-plugin/plugin.yaml", "field": "version" }
  ],
  "audit": {
    "exclude": ["RELEASE-NOTES.md", "tests/"]
  }
}
JSON
  cat >"$repo/.hermes-plugin/plugin.yaml" <<'YAML'
name: wiserkit
# keep this comment
version: "1.2.3"  # keep this comment

description: Demo manifest
YAML
}

run_bump() {
  local repo="$1"
  shift
  STATUS=0
  OUT="$(cd "$repo" && python3 "$repo/scripts/bump-version.py" "$@" 2>&1)" \
    || STATUS=$?
}

echo "Version bump script tests"

# --- help, check, audit ---------------------------------------------------
repo="$TEST_ROOT/happy"
make_repo "$repo"

run_bump "$repo" --help
assert_equals "$STATUS" "0" "--help exits 0"
assert_contains "$OUT" "Usage:" "--help prints usage"

run_bump "$repo" --check
assert_equals "$STATUS" "0" "--check exits 0 when in sync"
assert_contains "$OUT" "1.2.3" "--check reports the current version"
assert_contains "$OUT" "in sync" "--check reports sync"

run_bump "$repo" --audit
assert_equals "$STATUS" "0" "--audit exits 0 on a clean fixture"
assert_contains "$OUT" "All clear" "--audit reports a clean repository"

# --- bump preserves formatting -------------------------------------------
plugin="$repo/.hermes-plugin/plugin.yaml"
cp "$plugin" "$TEST_ROOT/plugin.before"
run_bump "$repo" 2.3.4
assert_equals "$STATUS" "0" "bump exits 0"
assert_contains "$OUT" "1.2.3 -> 2.3.4" "bump reports the transition"
body="$(cat "$plugin")"
assert_contains "$body" 'version: "2.3.4"  # keep this comment' "bump preserves quoting and inline comments"
assert_contains "$body" '# keep this comment' "bump preserves standalone comments"
assert_equals "$(wc -l <"$TEST_ROOT/plugin.before" | tr -d ' ')" \
  "$(wc -l <"$plugin" | tr -d ' ')" "bump preserves the line count"
run_bump "$repo" --check
assert_equals "$STATUS" "0" "post-bump check exits 0"
assert_contains "$OUT" "2.3.4" "post-bump check reports the new version"

# --- invalid new version --------------------------------------------------
cp "$plugin" "$TEST_ROOT/plugin.before-invalid"
run_bump "$repo" 1.2
assert_equals "$STATUS" "1" "invalid new version exits 1"
assert_contains "$OUT" "does not look like a version" "invalid version explains why"
if cmp -s "$TEST_ROOT/plugin.before-invalid" "$plugin"; then
  pass "invalid version leaves the manifest unchanged"
else
  fail "invalid version leaves the manifest unchanged"
fi

# --- CRLF line endings are preserved -------------------------------------
repo_crlf="$TEST_ROOT/crlf"
make_repo "$repo_crlf"
printf 'name: wiserkit\r\nversion: "1.2.3"\r\ndescription: CRLF manifest\r\n' \
  >"$repo_crlf/.hermes-plugin/plugin.yaml"
run_bump "$repo_crlf" 2.3.4
assert_equals "$STATUS" "0" "CRLF bump exits 0"
if grep -q $'\r' "$repo_crlf/.hermes-plugin/plugin.yaml"; then
  pass "bump preserves CRLF line endings"
else
  fail "bump preserves CRLF line endings"
fi
assert_contains "$(cat "$repo_crlf/.hermes-plugin/plugin.yaml")" \
  'version: "2.3.4"' "CRLF bump updates the version"

# --- non-string YAML version ---------------------------------------------
repo_nonstring="$TEST_ROOT/nonstring"
make_repo "$repo_nonstring"
sed -i 's/^version: .*/version: 123/' "$repo_nonstring/.hermes-plugin/plugin.yaml"
cp "$repo_nonstring/.hermes-plugin/plugin.yaml" "$TEST_ROOT/nonstring.before"
run_bump "$repo_nonstring" --check
assert_equals "$STATUS" "1" "non-string YAML version exits 1"
assert_contains "$OUT" "not a YAML string" "non-string version explains why"
if cmp -s "$TEST_ROOT/nonstring.before" \
  "$repo_nonstring/.hermes-plugin/plugin.yaml"; then
  pass "non-string version leaves the manifest unchanged"
else
  fail "non-string version leaves the manifest unchanged"
fi

# --- missing version key --------------------------------------------------
repo_missing="$TEST_ROOT/missing"
make_repo "$repo_missing"
grep -v '^version:' "$repo_missing/.hermes-plugin/plugin.yaml" \
  >"$TEST_ROOT/missing.yaml"
mv "$TEST_ROOT/missing.yaml" "$repo_missing/.hermes-plugin/plugin.yaml"
run_bump "$repo_missing" --check
assert_equals "$STATUS" "1" "missing version key exits 1"
assert_contains "$OUT" "no top-level" "missing version key explains why"

# --- preflight prevents partial writes -----------------------------------
repo_two="$TEST_ROOT/two-targets"
make_repo "$repo_two"
cat >"$repo_two/other.yaml" <<'YAML'
name: other
version: 123
YAML
cat >"$repo_two/.version-bump.json" <<'JSON'
{
  "files": [
    { "path": ".hermes-plugin/plugin.yaml", "field": "version" },
    { "path": "other.yaml", "field": "version" }
  ],
  "audit": { "exclude": [] }
}
JSON
cp "$repo_two/.hermes-plugin/plugin.yaml" "$TEST_ROOT/two.before"
run_bump "$repo_two" 9.9.9
assert_equals "$STATUS" "1" "invalid second target exits 1"
if cmp -s "$TEST_ROOT/two.before" "$repo_two/.hermes-plugin/plugin.yaml"; then
  pass "no manifest is written when preflight fails"
else
  fail "no manifest is written when preflight fails"
fi

# --- drift detection ------------------------------------------------------
repo_drift="$TEST_ROOT/drift"
make_repo "$repo_drift"
cat >"$repo_drift/other.yaml" <<'YAML'
name: other
version: "7.8.9"
YAML
cat >"$repo_drift/.version-bump.json" <<'JSON'
{
  "files": [
    { "path": ".hermes-plugin/plugin.yaml", "field": "version" },
    { "path": "other.yaml", "field": "version" }
  ],
  "audit": { "exclude": [] }
}
JSON
run_bump "$repo_drift" --check
assert_equals "$STATUS" "1" "drift exits 1"
assert_contains "$OUT" "DRIFT DETECTED" "drift is reported"

# --- audit boundaries -----------------------------------------------------
repo_audit="$TEST_ROOT/audit"
make_repo "$repo_audit"
sed -i 's/1\.2\.3/4.0.0/' "$repo_audit/.hermes-plugin/plugin.yaml"
cat >"$repo_audit/server.js" <<'EOF'
host = "10.4.0.0"
EOF
cat >"$repo_audit/INSTALL.md" <<'EOF'
pin: wiserkit.git#v4.0.0
EOF
cat >"$repo_audit/RELEASE-NOTES.md" <<'EOF'
version 4.0.0
EOF
mkdir -p "$repo_audit/tests"
printf 'version 4.0.0\n' >"$repo_audit/tests/fixture.md"
run_bump "$repo_audit" --audit
assert_equals "$STATUS" "1" "--audit exits 1 when undeclared versions exist"
assert_contains "$OUT" "INSTALL.md" "--audit reports an undeclared version"
assert_not_contains "$OUT" "server.js" "--audit ignores version substrings in IP addresses"
assert_not_contains "$OUT" "RELEASE-NOTES.md" "--audit honors excluded files"
assert_not_contains "$OUT" "tests/fixture.md" "--audit honors excluded directories"

rm "$repo_audit/INSTALL.md"
run_bump "$repo_audit" --audit
assert_equals "$STATUS" "0" "--audit exits 0 after the undeclared file is removed"
assert_contains "$OUT" "All clear" "--audit reports clean after removal"

# --- JSON + YAML manifest support ----------------------------------------
make_json_repo() {
  local repo="$1"
  make_repo "$repo"
  mkdir -p "$repo/.antigravity-plugin"
  cat >"$repo/.version-bump.json" <<'JSON'
{
  "files": [
    { "path": ".hermes-plugin/plugin.yaml", "field": "version" },
    { "path": ".antigravity-plugin/plugin.json", "field": "version" }
  ],
  "audit": {
    "exclude": ["RELEASE-NOTES.md", "tests/"]
  }
}
JSON
  cat >"$repo/.antigravity-plugin/plugin.json" <<'JSON'
{
  "name": "wiserkit",
  "version": "1.2.3",
  "description": "Demo plugin"
}
JSON
}

repo_json="$TEST_ROOT/json-happy"
make_json_repo "$repo_json"
json_manifest="$repo_json/.antigravity-plugin/plugin.json"
run_bump "$repo_json" --check
assert_equals "$STATUS" "0" "YAML+JSON --check exits 0 when in sync"
assert_contains "$OUT" ".antigravity-plugin/plugin.json" "YAML+JSON --check lists JSON manifest"
run_bump "$repo_json" --audit
assert_equals "$STATUS" "0" "YAML+JSON --audit exits 0 when clean"
cp "$json_manifest" "$TEST_ROOT/json.before"
run_bump "$repo_json" 2.3.4
assert_equals "$STATUS" "0" "YAML+JSON bump exits 0"
assert_contains "$(cat "$repo_json/.hermes-plugin/plugin.yaml")" 'version: "2.3.4"  # keep this comment' "YAML+JSON bump updates YAML"
assert_contains "$(cat "$json_manifest")" '  "version": "2.3.4",' "YAML+JSON bump updates JSON and preserves indentation"
assert_equals "$(wc -l <"$TEST_ROOT/json.before" | tr -d ' ')" \
  "$(wc -l <"$json_manifest" | tr -d ' ')" "JSON bump preserves line count"
python3 - "$json_manifest" <<'PY'
import json, sys
from pathlib import Path
text = Path(sys.argv[1]).read_text(encoding="utf-8")
data = json.loads(text)
assert list(data.keys()) == ["name", "version", "description"], list(data.keys())
assert data["version"] == "2.3.4"
assert text.endswith("\n")
PY
if (($? == 0)); then
  pass "JSON bump preserves key order and trailing newline"
else
  fail "JSON bump preserves key order and trailing newline"
fi
run_bump "$repo_json" --check
assert_equals "$STATUS" "0" "YAML+JSON post-bump --check exits 0"

# --- JSON CRLF preservation -----------------------------------------------
repo_json_crlf="$TEST_ROOT/json-crlf"
make_json_repo "$repo_json_crlf"
printf '{\r\n  "name": "wiserkit",\r\n  "version": "1.2.3"\r\n}\r\n' \
  >"$repo_json_crlf/.antigravity-plugin/plugin.json"
run_bump "$repo_json_crlf" 2.3.4
assert_equals "$STATUS" "0" "JSON CRLF bump exits 0"
if grep -q $'\r' "$repo_json_crlf/.antigravity-plugin/plugin.json"; then
  pass "JSON bump preserves CRLF line endings"
else
  fail "JSON bump preserves CRLF line endings"
fi
assert_contains "$(cat "$repo_json_crlf/.antigravity-plugin/plugin.json")" \
  '"version": "2.3.4"' "JSON CRLF bump updates version"

# --- JSON nested version ignored when top-level exists --------------------
repo_json_nested="$TEST_ROOT/json-nested"
make_json_repo "$repo_json_nested"
cat >"$repo_json_nested/.antigravity-plugin/plugin.json" <<'JSON'
{
  "nested": {
    "version": "9.9.9"
  },
  "description": "Contains \"version\": \"1.2.3\" text",
  "version": "1.2.3"
}
JSON
run_bump "$repo_json_nested" 3.4.5
assert_equals "$STATUS" "0" "JSON nested+escaped bump exits 0"
python3 - "$repo_json_nested/.antigravity-plugin/plugin.json" <<'PY'
import json, sys
from pathlib import Path
data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert data["nested"]["version"] == "9.9.9", data["nested"]
assert data["description"] == 'Contains "version": "1.2.3" text', data["description"]
assert data["version"] == "3.4.5", data["version"]
PY
if (($? == 0)); then
  pass "JSON bump updates only top-level version and preserves nested/escaped text"
else
  fail "JSON bump updates only top-level version and preserves nested/escaped text"
fi

# --- JSON nested-only version rejected ------------------------------------
repo_json_nested_only="$TEST_ROOT/json-nested-only"
make_json_repo "$repo_json_nested_only"
cat >"$repo_json_nested_only/.antigravity-plugin/plugin.json" <<'JSON'
{
  "nested": {
    "version": "1.2.3"
  }
}
JSON
run_bump "$repo_json_nested_only" --check
assert_equals "$STATUS" "1" "JSON nested-only version exits 1"

# --- JSON duplicate top-level version rejected ----------------------------
repo_json_dup_nonstring="$TEST_ROOT/json-dup-nonstring"
make_json_repo "$repo_json_dup_nonstring"
cat >"$repo_json_dup_nonstring/.antigravity-plugin/plugin.json" <<'JSON'
{
  "version": 123,
  "version": "1.2.3"
}
JSON
run_bump "$repo_json_dup_nonstring" --check
assert_equals "$STATUS" "1" "JSON duplicate non-string+string version exits 1"

repo_json_dup_unicode="$TEST_ROOT/json-dup-unicode"
make_json_repo "$repo_json_dup_unicode"
cat >"$repo_json_dup_unicode/.antigravity-plugin/plugin.json" <<'JSON'
{
  "\u0076ersion": null,
  "version": "1.2.3"
}
JSON
run_bump "$repo_json_dup_unicode" --check
assert_equals "$STATUS" "1" "JSON duplicate unicode-escaped+string version exits 1"

repo_json_dup_str="$TEST_ROOT/json-dup-str"
make_json_repo "$repo_json_dup_str"
cat >"$repo_json_dup_str/.antigravity-plugin/plugin.json" <<'JSON'
{
  "version": "1.2.3",
  "version": "1.2.3"
}
JSON
run_bump "$repo_json_dup_str" --check
assert_equals "$STATUS" "1" "JSON duplicate string+string version exits 1"

# --- JSON non-string version rejected and unchanged -----------------------
repo_json_nonstring="$TEST_ROOT/json-nonstring"
make_json_repo "$repo_json_nonstring"
cat >"$repo_json_nonstring/.antigravity-plugin/plugin.json" <<'JSON'
{
  "name": "wiserkit",
  "version": 123
}
JSON
cp "$repo_json_nonstring/.antigravity-plugin/plugin.json" "$TEST_ROOT/json-nonstring.before"
run_bump "$repo_json_nonstring" --check
assert_equals "$STATUS" "1" "JSON non-string version exits 1"
if cmp -s "$TEST_ROOT/json-nonstring.before" "$repo_json_nonstring/.antigravity-plugin/plugin.json"; then
  pass "JSON non-string version leaves manifest unchanged"
else
  fail "JSON non-string version leaves manifest unchanged"
fi

# --- invalid JSON rejected and preflight blocks YAML write ----------------
repo_json_invalid="$TEST_ROOT/json-invalid"
make_json_repo "$repo_json_invalid"
printf '{invalid json\n' >"$repo_json_invalid/.antigravity-plugin/plugin.json"
cp "$repo_json_invalid/.hermes-plugin/plugin.yaml" "$TEST_ROOT/yaml-preflight.before"
cp "$repo_json_invalid/.antigravity-plugin/plugin.json" "$TEST_ROOT/json-invalid.before"
run_bump "$repo_json_invalid" 9.9.9
assert_equals "$STATUS" "1" "invalid JSON target exits 1"
if cmp -s "$TEST_ROOT/yaml-preflight.before" "$repo_json_invalid/.hermes-plugin/plugin.yaml"; then
  pass "invalid JSON prevents writing YAML manifest"
else
  fail "invalid JSON prevents writing YAML manifest"
fi
if cmp -s "$TEST_ROOT/json-invalid.before" "$repo_json_invalid/.antigravity-plugin/plugin.json"; then
  pass "invalid JSON leaves JSON manifest unchanged"
else
  fail "invalid JSON leaves JSON manifest unchanged"
fi

# --- YAML vs JSON drift detection -----------------------------------------
repo_json_drift="$TEST_ROOT/json-drift"
make_json_repo "$repo_json_drift"
cat >"$repo_json_drift/.antigravity-plugin/plugin.json" <<'JSON'
{
  "name": "wiserkit",
  "version": "7.8.9"
}
JSON
run_bump "$repo_json_drift" --check
assert_equals "$STATUS" "1" "YAML vs JSON drift exits 1"
assert_contains "$OUT" "DRIFT DETECTED" "YAML vs JSON drift is reported"

echo
if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES assertion(s) failed"
  exit 1
fi
echo "PASS: bump-version"
