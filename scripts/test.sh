#!/usr/bin/env bash
# test.sh — run the Turing Agents test suite. Uses .venv if present, else system python.
#   scripts/test.sh              run all tests
#   scripts/test.sh --cov        with coverage
#   scripts/test.sh tests/test_core.py -k conduct   passthrough to pytest
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="python3"; [ -x ".venv/bin/python" ] && PY=".venv/bin/python"

if ! "$PY" -c "import pytest" 2>/dev/null; then
  echo "pytest not found. Set up the dev env:"
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt"
  exit 1
fi

if [ "${1:-}" = "--cov" ]; then
  shift
  set -- --cov=turing_core --cov=turing_mcp --cov-report=term-missing "$@"
fi
exec "$PY" -m pytest "$@"
