#!/usr/bin/env bash
# Rebuild everything from the SEC's own files, without the Archive. About 6 GB of downloads; about 15 minutes on two cores after that.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SEC_USER_AGENT:?Set SEC_USER_AGENT to 'Your Name your@email' (SEC fair-access policy)}"
python code/01_download.py
python code/02_fetch_reference.py
python code/03_extract.py
python code/04_build.py
python code/05_analyze.py
python code/06_exclusion_mapping_audit.py
python code/07_validate_filings.py
python code/08_figures.py
python code/09_manuscript.py
python code/10_docs.py
python -m pytest -q code/test_dataset.py
