#!/usr/bin/env bash
# Install the pinned research stack for the current user.
# Safe to run more than once.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

python3 -m pip install --user --disable-pip-version-check -r requirements.txt
python3 -c 'import pandas, openpyxl; print(pandas.__version__, openpyxl.__version__)'
