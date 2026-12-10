#!/bin/bash
# Temporary preview of the site through a Cloudflare quick tunnel (T1576). Nothing is published on the real domain:
# the address is a random https://<words>.trycloudflare.com, it lives only while this Mac runs the tunnel,
# and it closes by itself after PREVIEW_TTL seconds (default 6 hours).
# Not for the app server (tunnels for it were dropped in T719).
#
# Usage: bash sito-web/scripts/preview-tunnel.sh [start]    build dist/, serve it, open the tunnel, write prove/preview/URL.txt
#        bash sito-web/scripts/preview-tunnel.sh stop       close tunnel, server and timer
#        bash sito-web/scripts/preview-tunnel.sh status     say what is running
# Options (environment): PREVIEW_TTL=60 (seconds before the automatic stop), PREVIEW_PORT=4173 (first port tried),
#        PREVIEW_SKIP_BUILD=1 (reuse dist/ as it is), CLOUDFLARED=/path/to/cloudflared.
# If cloudflared cannot be found the preview falls back to the local network address (same Wi-Fi only).
#        The same as flags after start: --ttl 60, --port 4173, --skip-build.
set -u
SITE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$SITE/prove/preview"
STATE="$OUT/.state"
TTL="${PREVIEW_TTL:-21600}"
FIRST_PORT="${PREVIEW_PORT:-4173}"
SKIP_BUILD="${PREVIEW_SKIP_BUILD:-0}"
ACTION="${1:-start}"
[ $# -gt 0 ] && shift
while [ $# -gt 0 ]; do
  case "$1" in
    --ttl) TTL="$2"; shift 2 ;;
    --port) FIRST_PORT="$2"; shift 2 ;;
    --skip-build) SKIP_BUILD=1; shift ;;
    *) [ "$ACTION" = "_timer" ] && { TTL="$1"; shift; continue; }; echo "unknown option $1"; exit 2 ;;
  esac
done
case "$TTL" in ''|*[!0-9]*) echo "--ttl wants seconds"; exit 2 ;; esac
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
mkdir -p "$OUT" "$STATE"

say() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a "$OUT/history.log"; }

# kill the process of a pid file, only if it is still the command we started
stop_pid() {
  local file="$STATE/$1.pid" want="$2" pid
  [ -f "$file" ] || return 0
  pid="$(cat "$file")"
  if [ -n "$pid" ] && ps -p "$pid" -o command= 2>/dev/null | grep -q -- "$want"; then
    kill "$pid" 2>/dev/null
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      ps -p "$pid" >/dev/null 2>&1 || break
      sleep 0.3
    done
    ps -p "$pid" >/dev/null 2>&1 && kill -9 "$pid" 2>/dev/null
    say "stopped $1 (pid $pid)"
  fi
  rm -f "$file"
}

alive() {
  local file="$STATE/$1.pid"
  [ -f "$file" ] && ps -p "$(cat "$file")" -o command= 2>/dev/null | grep -q -- "$2"
}

do_stop() {
  local why="${1:-by hand}"
  stop_pid tunnel "cloudflared"
  stop_pid server "preview-server.py"
  # the timer is not killed when it is the one calling stop
  [ "$why" = "timer" ] || stop_pid timer "preview-tunnel.sh"
  rm -f "$STATE/timer.pid"
  if [ -f "$OUT/URL.txt" ] && ! grep -q '^closed' "$OUT/URL.txt"; then
    echo "closed $(date '+%Y-%m-%d %H:%M:%S') ($why): run sito-web/scripts/preview-tunnel.sh again for a new address" > "$OUT/URL.txt"
  fi
  say "preview closed ($why)"
}

find_cloudflared() {
  local c
  for c in "${CLOUDFLARED:-}" "$(command -v cloudflared 2>/dev/null)" "$HOME/.local/bin/cloudflared" "$SITE/scripts/bin/cloudflared"; do
    [ -n "$c" ] && [ -x "$c" ] && { echo "$c"; return 0; }
  done
  return 1
}

free_port() {
  python3 -I - "$1" <<'EOF'
import socket, sys
port = int(sys.argv[1])
while port < int(sys.argv[1]) + 100:
    with socket.socket() as s:
        try:
            s.bind(("0.0.0.0", port))
            print(port)
            break
        except OSError:
            port += 1
EOF
}

do_start() {
  if alive server "preview-server.py" || alive tunnel "cloudflared"; then
    echo "a preview is already running: $(head -1 "$OUT/URL.txt" 2>/dev/null). Close it first with: $0 stop"
    exit 1
  fi
  do_stop "before a new start" >/dev/null

  if [ "$SKIP_BUILD" != "1" ]; then
    say "build: build-lang, build-waitlist, pack"
    python3 -I "$SITE/tools/build-lang.py" > "$OUT/build.log" 2>&1 \
      && python3 -I "$SITE/tools/build-waitlist.py" >> "$OUT/build.log" 2>&1 \
      && python3 -I "$SITE/tools/pack.py" >> "$OUT/build.log" 2>&1
    if [ $? -ne 0 ]; then
      say "build FAILED, see prove/preview/build.log"
      tail -5 "$OUT/build.log"
      exit 1
    fi
    tail -3 "$OUT/build.log"
  fi

  local cf port lan="" url
  cf="$(find_cloudflared)" || lan="--lan"
  port="$(free_port "$FIRST_PORT")"
  [ -n "$port" ] || { say "no free port from $FIRST_PORT"; exit 1; }

  nohup python3 -I "$SITE/scripts/preview-server.py" "$port" $lan > "$OUT/server.log" 2>&1 &
  echo $! > "$STATE/server.pid"
  for _ in $(seq 1 20); do
    python3 -I -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:$port/', timeout=2)" 2>/dev/null && break
    sleep 0.3
  done
  alive server "preview-server.py" || { say "server did not start:"; cat "$OUT/server.log"; exit 1; }
  say "server on port $port (pid $(cat "$STATE/server.pid"))"

  if [ -n "$lan" ]; then
    local ip
    ip="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)"
    url="http://$ip:$port/"
    say "cloudflared not found: local network only (same Wi-Fi), $url"
  else
    # quick tunnel: no account, no login (a ~/.cloudflared/config.yml of a named tunnel would get in the way)
    [ -f "$HOME/.cloudflared/config.yml" ] && say "warning: ~/.cloudflared/config.yml exists, the quick tunnel may refuse it"
    nohup "$cf" tunnel --no-autoupdate --url "http://127.0.0.1:$port" > "$OUT/cloudflared.log" 2>&1 &
    echo $! > "$STATE/tunnel.pid"
    url=""
    for _ in $(seq 1 60); do
      url="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$OUT/cloudflared.log" | head -1)"
      [ -n "$url" ] && break
      alive tunnel "cloudflared" || break
      sleep 0.5
    done
    if [ -z "$url" ]; then
      say "tunnel did not give an address, see prove/preview/cloudflared.log"
      tail -5 "$OUT/cloudflared.log"
      do_stop "tunnel failed"
      exit 1
    fi
    say "tunnel $url (pid $(cat "$STATE/tunnel.pid"), $cf)"
  fi

  # automatic stop: a detached timer that calls "stop timer" after TTL seconds
  nohup bash "$SITE/scripts/preview-tunnel.sh" _timer "$TTL" > /dev/null 2>&1 &
  echo $! > "$STATE/timer.pid"
  local until
  until="$(date -v+"$TTL"S '+%Y-%m-%d %H:%M:%S')"
  printf '%s\nopen until %s (then it closes by itself), port %s\n' "$url" "$until" "$port" > "$OUT/URL.txt"
  say "preview open until $until"
  cat "$OUT/URL.txt"
}

case "$ACTION" in
  start) do_start ;;
  stop) do_stop "by hand" ;;
  _timer)
    # stopping by hand kills this timer: take the sleep down with it
    sleep "$TTL" &
    NAP=$!
    trap 'kill $NAP 2>/dev/null; exit 0' TERM
    wait "$NAP"
    do_stop "timer" ;;
  status)
    for p in server:preview-server.py tunnel:cloudflared timer:preview-tunnel.sh; do
      if alive "${p%%:*}" "${p#*:}"; then echo "${p%%:*}: running (pid $(cat "$STATE/${p%%:*}.pid"))"; else echo "${p%%:*}: not running"; fi
    done
    cat "$OUT/URL.txt" 2>/dev/null ;;
  *) echo "usage: $0 [start|stop|status]"; exit 2 ;;
esac
