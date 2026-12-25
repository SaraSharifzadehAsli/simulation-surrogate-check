#!/bin/sh
# Run the whole study. Argument: the folder with the course project's policy code (default: course-code).
# Workers for the simulations: WORKERS=4 by default.
set -e
D="${1:-course-code}"
.venv/bin/python model.py "$D"
.venv/bin/python design.py "$D" --workers "${WORKERS:-4}"
.venv/bin/python emulate.py
.venv/bin/python screen.py
.venv/bin/python check.py
