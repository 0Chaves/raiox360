#!/usr/bin/env bash
# bash iniciar.sh [testes | api | lote dados/urls.csv]
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
case "$1" in
  testes) .venv/bin/python -m pytest -q ;;
  lote) .venv/bin/python -m scripts.lote "$2" ;;
  api) .venv/bin/python -m uvicorn app.api:app --reload ;;
  *) .venv/bin/python -m streamlit run ui/painel.py ;;
esac
