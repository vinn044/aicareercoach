#!/usr/bin/env bash
set -euo pipefail

python -m pip install -r requirements.txt
npm --prefix frontend ci --include=dev
npm --prefix frontend run build

export FASTEMBED_CACHE_PATH="$PWD/.model-cache"
python -c 'from matching.embeddings import load_embedding_model; load_embedding_model().encode("Pathwise")'
