#!/bin/sh
# Builds ios6-manager-x86_64.AppImage from the committed tree. Run on Linux (or inside Docker):
#   APPIMAGE_EXTRACT_AND_RUN=1 sh linux/build-appimage.sh
# Needs git, tar, curl and the AppDir specs; Python/Tk come from the host system at run time.
set -e
cd "$(dirname "$0")/.."
ROOT=$(pwd)
TOOL=${APPIMAGETOOL:-/tmp/appimagetool.AppImage}
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
APPDIR="$OUT/iOS6Manager.AppDir"
mkdir -p "$APPDIR/usr/share/ios6-manager"
if git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
  git archive HEAD | tar -x -C "$APPDIR/usr/share/ios6-manager"
else
  tar -cf - --exclude=.git --exclude=work --exclude=ipsw --exclude=venv --exclude=third_party --exclude='*.AppImage' . | tar -x -C "$APPDIR/usr/share/ios6-manager"
fi
cp linux/ios6-manager.svg "$APPDIR/ios6-manager.svg"
cp linux/ios6-manager.svg "$APPDIR/.DirIcon"
cat > "$APPDIR/ios6-manager.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=iOS 6 Manager
Comment=iOS 6 manager for supported iPhones and iPod touch
Exec=AppRun
Icon=ios6-manager
Terminal=false
Categories=Utility;
DESK
cat > "$APPDIR/AppRun" <<'RUN'
#!/bin/sh
HERE=$(dirname "$(readlink -f "$0")")
exec sh "$HERE/usr/share/ios6-manager/launch.sh" "$@"
RUN
chmod +x "$APPDIR/AppRun"
if [ ! -x "$TOOL" ]; then
  case $(uname -m) in
    aarch64|arm64) A=aarch64 ;;
    x86_64|amd64) A=x86_64 ;;
    *) A=$(uname -m) ;;
  esac
  curl -fsSL -o "$TOOL" "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-${A}.AppImage"
  chmod +x "$TOOL"
fi
rm -f "$ROOT/ios6-manager-x86_64.AppImage"
ARCH=x86_64 "$TOOL" -n "$APPDIR" "$ROOT/ios6-manager-x86_64.AppImage"
( cd "$ROOT" && sha256sum ios6-manager-x86_64.AppImage > ios6-manager-x86_64.AppImage.sha256 && cat ios6-manager-x86_64.AppImage.sha256 )
