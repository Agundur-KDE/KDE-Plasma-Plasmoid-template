#!/usr/bin/env bash
# Run once after cloning; shared validation and literal replacements live in Python.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 scripts/rename-project.py
