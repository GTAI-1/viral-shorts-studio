#!/bin/bash
# The studio's one command. Example: ./vss.sh doctor
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="$HERE/.tools/venv/bin/python"
[ -x "$PY" ] || { echo "Not installed yet. Run: bash install.sh"; exit 1; }
cd "$HERE" && exec "$PY" -m vss "$@"
