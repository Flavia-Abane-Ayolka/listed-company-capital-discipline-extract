#!/usr/bin/env bash
# Rebuild everything from the SEC source files. About 6 GB of downloads; about 15 minutes on two cores after that.
set -euo pipefail
cd "$(dirname "$0")"
: "${SEC_USER_AGENT:?Set SEC_USER_AGENT to 'Your Name your@email' (SEC fair-access policy)}"
python scripts/01_download.py
python scripts/02_fetch_reference.py
python scripts/03_extract.py
python scripts/04_build.py
python scripts/05_analyze.py
python scripts/06_exclusion_mapping_audit.py
python scripts/07_validate_filings.py
python scripts/08_figures.py
python scripts/09_manuscript.py
python scripts/10_docs.py
python -m pytest -q tests
