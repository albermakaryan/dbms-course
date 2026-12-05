#!/usr/bin/env bash
# Clean caches in the course repo and find processes that run in the wrong folder.
#
#   ./clean.sh               delete caches, list marimo servers and stale terminals
#   ./clean.sh --dry-run     only show what would be deleted
#   ./clean.sh --stop-marimo also stop every running marimo server
#
# Deleted (all are recreated automatically when needed):
#   __marimo__/          marimo's saved cell outputs (it may show old outputs from here)
#   __pycache__/         Python bytecode
#   .ruff_cache/ .pytest_cache/ .ipynb_checkpoints/
# Never touched: .venv/, data, notebooks, .env files, diagrams/*.png and diagrams/.hashes.json.
#
# "Stale" process: one whose working folder is in backup/ or was deleted. That happens when
# a terminal was open in a folder that was later moved: the prompt shows the old path, but
# the shell (and marimo started from it) still runs in the moved folder.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
DRY=0
STOP=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --stop-marimo) STOP=1 ;;
    -h|--help) sed -n '2,17p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg (try --help)"; exit 1 ;;
  esac
done

echo "== Caches in $ROOT"
mapfile -t CACHES < <(find "$ROOT" -path "$ROOT/.venv" -prune -o -path "$ROOT/.git" -prune -o \
  -type d \( -name __marimo__ -o -name __pycache__ -o -name .ruff_cache \
             -o -name .pytest_cache -o -name .ipynb_checkpoints \) -print -prune)
if [ ${#CACHES[@]} -eq 0 ]; then
  echo "   none"
else
  for d in "${CACHES[@]}"; do
    echo "   ${d#"$ROOT"/}"
    [ "$DRY" -eq 1 ] || rm -rf -- "$d"
  done
  [ "$DRY" -eq 1 ] && echo "   (dry run: nothing deleted)" || echo "   deleted ${#CACHES[@]} folders"
fi

echo
echo "== Running marimo servers"
found=0
for pid in $(pgrep -u "$USER" -f "marimo (edit|run)" || true); do
  cwd="$(readlink "/proc/$pid/cwd" 2>/dev/null || echo '?')"
  args="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  case "$args" in *python*marimo*) ;; *) continue ;; esac   # skip the "uv run" wrapper
  found=1
  flag=""
  case "$cwd" in "$ROOT/backup"*|*" (deleted)") flag="   <-- STALE: runs in an old folder" ;; esac
  echo "   pid $pid  in ${cwd#"$ROOT"/}${flag}"
  echo "            ${args#*bin/}"
  if [ "$STOP" -eq 1 ] && [ "$DRY" -eq 0 ]; then kill "$pid" && echo "            stopped"; fi
done
[ "$found" -eq 1 ] || echo "   none"
[ "$found" -eq 1 ] && [ "$STOP" -eq 0 ] && echo "   (stop one: Ctrl+C in its terminal, or ./clean.sh --stop-marimo for all)"

echo
echo "== Terminals running in an old folder"
stale=0
for pid in $(pgrep -u "$USER" -x "bash|zsh|fish" || true); do
  cwd="$(readlink "/proc/$pid/cwd" 2>/dev/null || true)"
  case "$cwd" in
    "$ROOT/backup"*|*" (deleted)")
      stale=1
      echo "   pid $pid (tty $(ps -o tty= -p "$pid" | tr -d ' ')) is in ${cwd#"$ROOT"/}" ;;
  esac
done
if [ "$stale" -eq 1 ]; then
  echo "   Fix in that terminal:  cd \"\$PWD\"   (moves it to the folder its prompt shows)"
else
  echo "   none"
fi

echo
echo "Then: close old localhost:2718 browser tabs, start marimo on the file you want, e.g."
echo "   cd $ROOT/lectures/lecture_9 && uv run marimo edit lecture-09-notebook.py"
