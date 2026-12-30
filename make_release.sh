#!/bin/sh
# Builds ios6-manager.tar.gz (+ .sha256) for a GitHub release, with a ready-to-open macOS app bundle.
set -e
case "${1:-}" in
  ""|--mac-only) ;;
  *) echo "Usage: $0 [--mac-only]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")"
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
git archive HEAD | tar -x -C "$STAGE"
APP="$STAGE/iOS 6 Manager.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/ios6-manager"
git archive HEAD | tar -x -C "$APP/Contents/Resources/ios6-manager"
RES="$APP/Contents/Resources/ios6-manager"
test -x "$RES/launch.sh"
test -f "$RES/manager/workspace.py"
test -f "$RES/manager/assets/app-icon.icns"
cp "$RES/manager/assets/app-icon.icns" "$APP/Contents/Resources/AppIcon.icns"
while IFS= read -r file; do
  [ -n "$file" ] || continue
  test -f "$RES/$file" || { echo "Missing workspace source in Mac artifact: $file" >&2; exit 1; }
done < "$RES/manager/workspace-files.txt"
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
<key>CFBundleIconFile</key><string>AppIcon.icns</string>
<key>LSMinimumSystemVersion</key><string>10.13</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
EOF
cat > "$APP/Contents/MacOS/launcher" <<'EOF'
#!/bin/sh
D=$(cd "$(dirname "$0")/../Resources/ios6-manager" && pwd)
exec /bin/sh "$D/launch.sh" "$@"
EOF
chmod +x "$APP/Contents/MacOS/launcher"
rm -f ios6-manager.tar.gz ios6-manager.tar.gz.sha256
(cd "$STAGE" && COPYFILE_DISABLE=1 tar -czf "$OLDPWD/ios6-manager.tar.gz" * .githooks)
shasum -a 256 ios6-manager.tar.gz > ios6-manager.tar.gz.sha256
cat ios6-manager.tar.gz.sha256
# macOS disk image: the self-contained app plus a shortcut to /Applications.
DMG=$(mktemp -d)
trap 'rm -rf "$STAGE" "$DMG"' EXIT
cp -R "$APP" "$DMG/"
ln -s /Applications "$DMG/Applications"
rm -f ios6-manager.dmg ios6-manager.dmg.sha256
hdiutil create -volname "iOS 6 Manager" -srcfolder "$DMG" -fs HFS+ -format UDZO -ov ios6-manager.dmg >/dev/null
shasum -a 256 ios6-manager.dmg > ios6-manager.dmg.sha256
cat ios6-manager.dmg.sha256
[ "${1:-}" != "--mac-only" ] || exit 0
# Linux: the same tree (Python Tk manager, launch.sh) with a desktop entry.
LIN=$(mktemp -d)
trap 'rm -rf "$STAGE" "$DMG" "$LIN"' EXIT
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
