#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_repo.py
PYTHONPATH=services/privileged-broker:scripts python3 -m unittest discover -s tests -t . -v
