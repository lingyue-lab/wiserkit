#!/usr/bin/env bash
#
# Lint shell scripts in this repository.
#
# Usage:
#   scripts/lint-shell.sh [file ...]
#
# Runs shellcheck (if installed) and `bash -n` syntax checks on the given
# files, or on every shell script in the repository when no files are passed.
set -euo pipefail

usage() {
  sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
}

die() {
  echo "error: $*" >&2
  exit 1
}

is_shell_file() {
  local path="$1"
  local first_line=""
  [[ -f "$path" ]] || return 1
  case "$path" in
    *.sh) return 0 ;;
  esac
  IFS= read -r first_line <"$path" || true
  [[ "$first_line" =~ ^#!.*[/[:space:]](bash|dash|ksh|sh)([[:space:]]|$) ]]
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

files=()
if (($# > 0)); then
  for path in "$@"; do
    is_shell_file "$path" && files+=("$path")
  done
else
  while IFS= read -r -d '' path; do
    is_shell_file "$path" && files+=("$path")
  done < <(find "$REPO_ROOT" -type d -name .git -prune -o -type f -print0)
fi

if ((${#files[@]} == 0)); then
  echo "No shell files found."
  exit 0
fi

echo "Linting ${#files[@]} shell files"
if command -v shellcheck >/dev/null 2>&1; then
  shellcheck --severity=warning --external-sources --source-path=SCRIPTDIR "${files[@]}"
else
  echo "warning: shellcheck not installed; running syntax checks only" >&2
fi

for file in "${files[@]}"; do
  bash -n "$file"
done
echo "PASS"
