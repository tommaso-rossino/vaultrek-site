#!/bin/bash
# Local preview of the site. Usage: bash sito-web/serve.sh [port, default 8800]   (stop with Ctrl-C)
# Binds to every interface so a phone on the same Wi-Fi can open it too.
# A missing address answers with 404.html, as Cloudflare Pages does (tools/serve.py).
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${1:-8800}"
LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || true)"
echo "Vaultrek site: http://localhost:$PORT"
if [ -n "$LAN_IP" ]; then echo "On your phone (same Wi-Fi): http://$LAN_IP:$PORT"; fi
exec python3 "$DIR/tools/serve.py" "$PORT"
