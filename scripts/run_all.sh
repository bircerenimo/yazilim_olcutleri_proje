#!/usr/bin/env bash
# Tüm analizi baştan sona çalıştırır: indirme, CK, QMOOD hesapları, çapraz kontrol, grafik ve tablolar.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-.venv/bin/python}"
./scripts/fetch_versions.sh
./scripts/fetch_tools.sh
./scripts/run_ck.sh
"$PY" -m unittest discover -s tests -t .
"$PY" scripts/run_pipeline.py
"$PY" scripts/audit_outputs.py
"$PY" scripts/crosscheck.py
"$PY" scripts/make_figures.py
"$PY" scripts/make_tables.py
