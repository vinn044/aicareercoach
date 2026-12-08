#!/usr/bin/env bash
set -euo pipefail

export FASTEMBED_CACHE_PATH="$PWD/.model-cache"
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec python -m uvicorn backend.web:application --host 0.0.0.0 --port "${PORT:-8000}"
