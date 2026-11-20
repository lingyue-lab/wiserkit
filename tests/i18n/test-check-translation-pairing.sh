#!/usr/bin/env bash
# Tests for scripts/check_translation_pairing.py.
#
# Positive: the repository's real records and trees pass.
# Negative: one-sided drift, missing companion/record, missing frontmatter or
# switcher, and drifted code fences are all rejected.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CHECKER="$REPO_ROOT/scripts/check_translation_pairing.py"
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

run_checker() {
  STATUS=0
  OUT="$(cd "$REPO_ROOT" && python3 "$CHECKER" "$@" 2>&1)" || STATUS=$?
}

make_pair() {
  local dir="$1"
  mkdir -p "$dir"
  cat >"$dir/doc.md" <<'EOF'
---
title: Demo
---

<div align="center">

**English** | [中文](doc.zh-CN.md)

</div>

# Demo

Intro paragraph.

## One

English prose.

```bash
echo one
```
EOF
  cat >"$dir/doc.zh-CN.md" <<'EOF'
---
title: 演示
---

<div align="center">

[English](doc.md) | **中文**

</div>

# 演示

介绍段落。

## 一

中文正文。

```bash
echo one
```
EOF
  python3 "$CHECKER" --write "$dir/doc.md" >/dev/null || return 1
}

echo "Translation pairing checker tests"

# --- the repository's own records ----------------------------------------
run_checker --check-all
assert_equals "$STATUS" "0" "repository --check-all passes"
assert_contains "$OUT" "check-all: ok" "repository --check-all reports ok"

run_checker --check-tree docs
assert_equals "$STATUS" "0" "repository docs tree passes"
run_checker --check-tree skills
assert_equals "$STATUS" "0" "repository skills tree passes"
run_checker --check-tree . --depth 1
assert_equals "$STATUS" "0" "repository root depth-1 tree passes"

# --- positive fixture -----------------------------------------------------
positive="$TEST_ROOT/positive"
make_pair "$positive"
assert_equals "$?" "0" "--write creates a record for an aligned pair"
if [[ -s "$positive/doc.i18n.yaml" ]]; then
  pass "--write produces a non-empty record"
else
  fail "--write produces a non-empty record"
fi
run_checker "$positive/doc.md"
assert_equals "$STATUS" "0" "verify accepts an aligned pair"
run_checker --check-tree "$positive"
assert_equals "$STATUS" "0" "--check-tree accepts a complete pair"

# --- one-sided drift ------------------------------------------------------
drift="$TEST_ROOT/drift"
make_pair "$drift"
printf '\nExtra English-only prose.\n' >>"$drift/doc.md"
run_checker "$drift/doc.md"
assert_equals "$STATUS" "1" "one-sided drift exits 1"
assert_contains "$OUT" "out-of-sync" "one-sided drift is reported"
assert_contains "$OUT" "scripts/check_translation_pairing.py --write" \
  "drift message shows the re-record command"

# --- missing companion ----------------------------------------------------
missing_zh="$TEST_ROOT/missing-zh"
make_pair "$missing_zh"
rm "$missing_zh/doc.zh-CN.md"
run_checker "$missing_zh/doc.md"
assert_equals "$STATUS" "1" "missing companion exits 1"
assert_contains "$OUT" "missing Chinese companion" "missing companion is reported"

# --- missing record -------------------------------------------------------
missing_record="$TEST_ROOT/missing-record"
make_pair "$missing_record"
rm "$missing_record/doc.i18n.yaml"
run_checker "$missing_record/doc.md"
assert_equals "$STATUS" "1" "missing record exits 1"
assert_contains "$OUT" "missing record file" "missing record is reported"

# --- missing switcher -----------------------------------------------------
missing_switcher="$TEST_ROOT/missing-switcher"
make_pair "$missing_switcher"
grep -v '](doc.zh-CN.md)' "$missing_switcher/doc.md" >"$TEST_ROOT/no-switcher.md"
mv "$TEST_ROOT/no-switcher.md" "$missing_switcher/doc.md"
run_checker "$missing_switcher/doc.md"
assert_equals "$STATUS" "1" "missing switcher exits 1"
assert_contains "$OUT" "language switcher" "missing switcher is reported"

# --- missing frontmatter --------------------------------------------------
missing_frontmatter="$TEST_ROOT/missing-frontmatter"
make_pair "$missing_frontmatter"
tail -n +4 "$missing_frontmatter/doc.md" >"$TEST_ROOT/no-frontmatter.md"
mv "$TEST_ROOT/no-frontmatter.md" "$missing_frontmatter/doc.md"
run_checker "$missing_frontmatter/doc.md"
assert_equals "$STATUS" "1" "missing frontmatter exits 1"
assert_contains "$OUT" "frontmatter must start at byte 0" \
  "missing frontmatter is reported"

# --- fenced code drift ----------------------------------------------------
fence_drift="$TEST_ROOT/fence-drift"
make_pair "$fence_drift"
sed -i 's/echo one/echo two/' "$fence_drift/doc.zh-CN.md"
run_checker "$fence_drift/doc.md"
assert_equals "$STATUS" "1" "fenced code drift exits 1"
assert_contains "$OUT" "fenced code blocks differ" \
  "fenced code drift is reported"

# --- re-record after aligning --------------------------------------------
rerecord="$TEST_ROOT/rerecord"
make_pair "$rerecord"
printf '\nShared extra prose.\n' >>"$rerecord/doc.md"
printf '\nShared extra prose.\n' >>"$rerecord/doc.zh-CN.md"
run_checker "$rerecord/doc.md"
assert_equals "$STATUS" "1" "edited pair is out of sync before re-record"
run_checker --write "$rerecord/doc.md"
assert_equals "$STATUS" "0" "--write accepts an aligned edited pair"
run_checker "$rerecord/doc.md"
assert_equals "$STATUS" "0" "verify passes after re-record"

# --- new document without companion --------------------------------------
new_doc="$TEST_ROOT/new-doc"
mkdir -p "$new_doc"
cat >"$new_doc/fresh.md" <<'EOF'
---
title: Fresh
---

# Fresh

New document.
EOF
run_checker --check-tree "$new_doc"
assert_equals "$STATUS" "1" "--check-tree rejects a new unpaired document"
assert_contains "$OUT" "missing Chinese companion" \
  "unpaired document reports the missing companion"
assert_contains "$OUT" "missing consistency record" \
  "unpaired document reports the missing record"

echo
if ((FAILURES > 0)); then
  echo "FAIL: $FAILURES assertion(s) failed"
  exit 1
fi
echo "PASS: check-translation-pairing"
