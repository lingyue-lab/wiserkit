#!/usr/bin/env bash
# Thin wrapper so the version gate keeps superpowers' familiar entry point.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$SCRIPT_DIR/bump-version.py" "$@"
