#!/bin/bash
# Weight of the home page: total and by type, raw / gzip / brotli. Writes sito-web/PESO.md (T1451).
# Usage: bash sito-web/tools/peso.sh [--check]   (--check: budget table only, PESO.md untouched; exit 1 if a budget is broken)
# Needs gzip (python) and the brotli command (brew install brotli).
command -v brotli >/dev/null || { echo "brotli not found: brew install brotli"; exit 2; }
exec python3 -I "$(cd "$(dirname "$0")" && pwd)/peso.py" "$@"
