#!/bin/bash
# Keeps the local preview of the site running (T1451): a user LaunchAgent that runs serve.sh on port 8800.
# LAN only: no tunnel, nothing is exposed to the internet.
# Usage: bash sito-web/tools/install-preview.sh           install (or restart) and check
#        bash sito-web/tools/install-preview.sh remove    stop and remove the agent
set -u
LABEL="com.vaultrek.sito-anteprima"
SITE="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"
PORT=8800

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null
if [ "${1:-}" = "remove" ]; then
  rm -f "$PLIST"
  echo "removed $LABEL"
  exit 0
fi

mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$SITE/serve.sh</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>ThrottleInterval</key>
  <integer>10</integer>
  <key>StandardOutPath</key>
  <string>/tmp/$LABEL.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/$LABEL.log</string>
</dict>
</plist>
EOF

sleep 1
launchctl bootstrap "$DOMAIN" "$PLIST" || { echo "launchctl bootstrap failed"; exit 1; }

LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
for _ in 1 2 3 4 5 6 7 8 9 10; do
  curl -s -o /dev/null "http://localhost:$PORT/index.html" && break
  sleep 0.5
done
echo "agent: $(launchctl print "$DOMAIN/$LABEL" 2>/dev/null | grep -E '^\s*(state|pid) =' | tr -s ' \n\t' ' ')"
echo "listening: $(lsof -nP -iTCP:$PORT -sTCP:LISTEN 2>/dev/null | tail -n +2 | tr -s ' ' | cut -d' ' -f1,2,9)"
for HOST in localhost ${LAN_IP:-}; do
  for FILE in index.html og/og-home.png; do
    echo "$(curl -s -o /dev/null -w '%{http_code}' "http://$HOST:$PORT/$FILE") http://$HOST:$PORT/$FILE"
  done
done
