#!/usr/bin/env bash
set -e
mkdir -p data scripts
python3 -m venv .venv 2>/dev/null || python -m venv .venv
.venv/Scripts/pip.exe install -r requirement.txt 2>/dev/null || .venv/bin/pip install -r requirement.txt
