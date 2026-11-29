#!/bin/sh
# Usage: put your export at data/raw/apple_health_export/export.xml, then:  sh run_all.sh
set -e
python3 src/01_parse.py
python3 src/02_aggregate.py
python3 src/03_analysis.py
python3 src/04_regimes.py
