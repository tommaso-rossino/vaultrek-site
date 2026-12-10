#!/bin/bash
# Checks every local link of sito-web/, offline (adapted from design/sito/tools/check-links.sh).
# - href / src / poster in the pages and url() in the css: the file must exist.
# - #anchor and page.html#anchor: the page must have id="anchor".
# - http(s) links are listed, not fetched ([DOMAIN] addresses are placeholders). The og image file must exist in og/.
# - index.html must have the 7 sections in the final order.
# Usage: bash sito-web/tools/check-links.sh      (exit 1 if something is broken)
exec node "$(dirname "$0")/check-links.cjs"
