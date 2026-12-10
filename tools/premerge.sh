#!/bin/bash
# T1587 - gate before a merge of the site: `bash sito-web/tools/premerge.sh`.
# Builds dist/ again (dist/ is not in git, so a stale package must never be measured), then checks the weight
# budgets of tools/peso.py on it: JS at start (core.js) < 40 KB gzip, JS total (core + near + far) < 70 KB gzip,
# photos, first screen, #day, #social. PESO.md is not rewritten (peso.py --check). Then the SEO gate (scripts/check-seo.mjs)
# and the visit statistics gate (scripts/check-analytics.py, T1631).
# Stops at the first failure and prints the last line `PREMERGE OK` or `PREMERGE FAIL: <step>` (exit 1).
set -u
cd "$(dirname "$0")/.."

step() {
  local name="$1"
  shift
  echo "== premerge: $name"
  if ! "$@"; then
    echo "PREMERGE FAIL: $name"
    exit 1
  fi
}

step pack python3 -I tools/pack.py
step weight bash tools/peso.sh --check
# T1626: title, description, canonical, hreflang, Open Graph, sitemap and noindex of the package just built
step seo node scripts/check-seo.mjs
# T1631: visit statistics stay off without SITE_ANALYTICS_TOKEN and in a preview build; with a test token one snippet
# per public page, same JS bytes, budgets green. It rebuilds dist/ and leaves the package without statistics.
step analytics python3 -I scripts/check-analytics.py

echo "PREMERGE OK"
