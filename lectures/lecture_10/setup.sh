#!/usr/bin/env bash
# Lecture 10 — Part 0: create the lecture10 database.
#
#   ./setup.sh                      (from the lecture_10/ folder, or anywhere)
#
# Uses LECTURE10_DSN, the same connection string as the notebook
# (default postgresql://postgres:postgres@localhost:5432/lecture10).
# psql runs steps/00-setup.sql connected to the server's "postgres"
# database: it DROPS and recreates lecture10 (a few seconds).
# Needs psql on your PATH. The notebook runs this script at its start.
set -euo pipefail
cd "$(dirname "$0")"

DSN="${LECTURE10_DSN:-postgresql://postgres:postgres@localhost:5432/lecture10}"
ADMIN_DSN="${DSN%/*}/postgres"     # same server, the "postgres" database

psql "$ADMIN_DSN" -X -q -v ON_ERROR_STOP=1 -f steps/00-setup.sql
