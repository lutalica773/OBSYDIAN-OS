#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_repo.py
python3 scripts/validate_branding.py
python3 scripts/i18n_tool.py check
PYTHONPATH=services/privileged-broker:scripts python3 -m unittest discover -s tests -t . -v
