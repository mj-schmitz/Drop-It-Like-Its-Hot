#!/usr/bin/env bash
# Create .venv and install the pinned research stack.
# Safe to run more than once. The default python3 on this machine may be too old.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

pick_python() {
  local candidate ver major minor
  for candidate in python3.14 python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      ver="$("$candidate" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')"
      major="${ver%%.*}"
      minor="${ver#*.}"
      if [ "$major" -ge 3 ] && [ "$minor" -ge 11 ]; then
        command -v "$candidate"
        return
      fi
    fi
  done
  echo "Need Python 3.11 or newer." >&2
  exit 1
}

py="$(pick_python)"
if [ ! -d .venv ]; then
  "$py" -m venv .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
.venv/bin/python -c 'import pandas, openpyxl, pytest; print(pandas.__version__, openpyxl.__version__, pytest.__version__)'
