# Linux

The manager is plain Python + Tk, so the Linux build is the same tree as macOS.

Steps: unpack ios6-manager-linux.tar.gz, run ./tools/setup-linux.sh once, then ./launch.sh.

To add it to the desktop menu, copy linux/ios6-manager.desktop to ~/.local/share/applications/.
The Exec line runs launch.sh from the folder containing the .desktop file, so keep the file in
the unpacked folder or adjust the path.

Needs: Linux x86_64, about 30 GB free, python3 with Tk, libimobiledevice (iproxy), usbmuxd,
clang, ldid, make. No .app bundle on Linux (that is macOS-only). No Flatpak/AppImage is shipped.
