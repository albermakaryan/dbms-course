#!/usr/bin/env bash
# Build tasks/mongodb-atlas.zip, the folder students get.
# Leaves out .env (passwords), .venv/, __marimo__/, caches and prompt.md.
#   ./tasks/make-mongodb-atlas-zip.sh
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
rm -f mongodb-atlas.zip
zip -r -q mongodb-atlas.zip mongodb-atlas \
  -x 'mongodb-atlas/.env' 'mongodb-atlas/.venv/*' 'mongodb-atlas/__marimo__/*' \
     'mongodb-atlas/*/__marimo__/*' 'mongodb-atlas/__pycache__/*' 'mongodb-atlas/*/__pycache__/*' \
     'mongodb-atlas/prompt.md' 'mongodb-atlas/.ruff_cache/*' 'mongodb-atlas/results/raw/*.parquet' 'mongodb-atlas/results/analytics/*.csv' \
     'mongodb-atlas/.ipynb_checkpoints/*' 'mongodb-atlas/*/.ipynb_checkpoints/*' 'mongodb-atlas/.venv*'
# refuse to ship secrets or solutions
if unzip -l mongodb-atlas.zip | grep -E '\.env$|solution|prompt\.md|\.venv/|__marimo__/|ipynb_checkpoints' ; then
  echo "ERROR: the zip contains a file it must not; see the lines above"; rm -f mongodb-atlas.zip; exit 1
fi
unzip -l mongodb-atlas.zip
