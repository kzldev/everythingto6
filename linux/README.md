# Linux

The manager is plain Python + Tk, so the Linux build is the same tree as macOS.

Steps: take ios6-manager-x86_64.AppImage from the release (or a git checkout), run ./tools/setup-linux.sh once, then ./launch.sh.

To add it to the desktop menu, copy linux/ios6-manager.desktop to ~/.local/share/applications/.
The Exec line runs launch.sh from the folder containing the .desktop file, so keep the file in
the unpacked folder or adjust the path.

Needs: Linux x86_64, about 30 GB free, python3 with Tk, libimobiledevice (iproxy), usbmuxd,
clang, ldid, make. No .app bundle on Linux (that is macOS-only).

AppImage: the release ships ios6-manager-x86_64.AppImage (same tree, needs python3 with Tk on the
host). Rebuild it with `sh linux/build-appimage.sh` on Linux, or inside Docker:

    docker run --rm -v "$PWD":/w -w /w ubuntu:24.04 sh -c 'apt-get update -qq && apt-get install -y -qq curl ca-certificates file >/dev/null && APPIMAGE_EXTRACT_AND_RUN=1 sh linux/build-appimage.sh'
