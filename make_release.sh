#!/bin/sh
# Builds ios6-manager.tar.gz (+ .sha256) for a GitHub release, with a ready-to-open macOS app bundle.
set -e
cd "$(dirname "$0")"
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
git archive HEAD | tar -x -C "$STAGE"
APP="$STAGE/iOS 6 Manager.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cat > "$APP/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>iOS 6 Manager</string>
<key>CFBundleDisplayName</key><string>iOS 6 Manager</string>
<key>CFBundleIdentifier</key><string>org.kzldev.ios6manager</string>
<key>CFBundleExecutable</key><string>launcher</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1.0</string>
<key>LSMinimumSystemVersion</key><string>10.13</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
EOF
cat > "$APP/Contents/MacOS/launcher" <<'EOF'
#!/bin/sh
D=$(cd "$(dirname "$0")/../../.." && pwd)
exec /bin/sh "$D/launch.sh" "$@"
EOF
chmod +x "$APP/Contents/MacOS/launcher"
rm -f ios6-manager.tar.gz ios6-manager.tar.gz.sha256
(cd "$STAGE" && COPYFILE_DISABLE=1 tar -czf "$OLDPWD/ios6-manager.tar.gz" * .githooks)
shasum -a 256 ios6-manager.tar.gz > ios6-manager.tar.gz.sha256
cat ios6-manager.tar.gz.sha256
# Linux: the same tree (Python Tk manager, launch.sh) with a desktop entry.
LIN=$(mktemp -d)
trap 'rm -rf "$STAGE" "$LIN"' EXIT
git archive HEAD | tar -x -C "$LIN"
mkdir -p "$LIN/linux"
cat > "$LIN/linux/ios6-manager.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=iOS 6 Manager
Comment=iOS 6 manager for supported iPhones and iPod touch
Exec=sh -c 'cd "$(dirname "$1")/.." && exec ./launch.sh' -- %k
Terminal=false
Categories=Utility;
DESK
rm -f ios6-manager-linux.tar.gz ios6-manager-linux.tar.gz.sha256
(cd "$LIN" && COPYFILE_DISABLE=1 tar -czf "$OLDPWD/ios6-manager-linux.tar.gz" * .githooks)
shasum -a 256 ios6-manager-linux.tar.gz > ios6-manager-linux.tar.gz.sha256
cat ios6-manager-linux.tar.gz.sha256
