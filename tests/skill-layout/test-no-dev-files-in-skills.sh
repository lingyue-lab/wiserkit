#!/usr/bin/env bash
# Fails when a skill directory ships files meant for developing the skill
# (pressure-test scenarios / creation logs — agents can mistake them for live
# instructions).
#
# Bilingual pairing is enforced separately by
# tests/i18n/test-check-translation-pairing.sh.
#
# Usage: tests/skill-layout/test-no-dev-files-in-skills.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

failed=0

dev_files=$(find "$REPO_ROOT/skills" -type f \( -name 'CREATION-LOG.md' -o -name 'test-*.md' \) | sort)
if [[ -n "$dev_files" ]]; then
  while IFS= read -r file; do
    echo "FAIL: ${file#"$REPO_ROOT"/} is skill-development material inside an installed skill" >&2
    failed=1
  done <<<"$dev_files"
fi

if ((failed)); then
  echo "Keep development material under tests/." >&2
  exit 1
fi
echo "PASS: skills/ contains no development material"
