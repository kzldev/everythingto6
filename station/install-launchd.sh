#!/bin/bash
# Install (or remove) the boot station as a LaunchAgent so it starts at login.
set -euo pipefail
DIR=$(cd "$(dirname "$0")" && pwd)
PLIST="$HOME/Library/LaunchAgents/com.kzldev.ios6bootstation.plist"
if [ "${1:-}" = uninstall ]; then
  launchctl bootout "gui/$(id -u)/com.kzldev.ios6bootstation" 2>/dev/null || true
  rm -f "$PLIST"; echo "boot station LaunchAgent removed"; exit 0
fi
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.kzldev.ios6bootstation</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>$DIR/bootstation.sh</string></array>
<key>RunAtLoad</key><true/>
<key>KeepAlive</key><true/>
<key>StandardOutPath</key><string>/tmp/ios6bootstation.out</string>
<key>StandardErrorPath</key><string>/tmp/ios6bootstation.err</string>
</dict></plist>
EOF
launchctl bootout "gui/$(id -u)/com.kzldev.ios6bootstation" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "boot station installed and started: $PLIST"
