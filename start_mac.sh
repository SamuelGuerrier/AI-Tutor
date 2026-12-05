#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11 or newer is required. Install it from python.org, then run this command again.")'
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install -r requirements.txt
if ! .venv/bin/python -c 'from dotenv import dotenv_values; from pathlib import Path; import sys; sys.exit(0 if dotenv_values(Path(".env")).get("OPENAI_API_KEY") else 1)'; then
    .venv/bin/python configure.py
fi
exec .venv/bin/python -m streamlit run app.py
