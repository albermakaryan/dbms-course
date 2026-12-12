#!/usr/bin/env bash
# Lecture 11 — Part 0: create the lecture11 database.
#
#   ./setup.sh                      (from the lecture_11/ folder, or anywhere)
#
# Uses LECTURE11_DSN, the same connection string as the notebook
# (default postgresql://postgres:postgres@localhost:5432/lecture11).
# psql runs steps/00-setup.sql connected to the server's "postgres"
# database: it DROPS and recreates lecture11 (a few seconds).
# Needs psql on your PATH. The notebook runs this script at its start.
set -euo pipefail
cd "$(dirname "$0")"

mkdir -p files                     # where the DuckDB parts (steps 04-07) write
DSN="${LECTURE11_DSN:-postgresql://postgres:postgres@localhost:5432/lecture11}"
ADMIN_DSN="${DSN%/*}/postgres"     # same server, the "postgres" database

psql "$ADMIN_DSN" -X -q -v ON_ERROR_STOP=1 -f steps/00-setup.sql
