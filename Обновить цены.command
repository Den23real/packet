#!/bin/zsh
set -eu
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import xlrd, openpyxl' 2>/dev/null; then
  .venv/bin/python -m pip install -r scripts/requirements.txt
fi
.venv/bin/python scripts/build.py
.venv/bin/python scripts/check_site.py
echo 'Цены обновлены локально. Откройте price.html для проверки.'
