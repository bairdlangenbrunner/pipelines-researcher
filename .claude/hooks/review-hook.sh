#!/bin/sh
# Runs the review-page hook (build_all.py --hook EVENT) with a Python that has the repo's packages.
# The python3 first on PATH (Homebrew) has no openpyxl or pandas, so every hook run failed on import.
PY="${GEM_PYTHON:-$HOME/miniconda3/bin/python3}"
[ -x "$PY" ] || PY=python3
exec "$PY" "$CLAUDE_PROJECT_DIR/review_app/build_all.py" --hook "$1"
