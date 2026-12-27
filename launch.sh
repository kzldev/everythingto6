#!/bin/sh
# Starts iOS 6 Manager. Needs Python 3 with Tk (macOS system or Homebrew Python).
cd "$(dirname "$0")" || exit 1
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin"
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  p=$(command -v "$c" 2>/dev/null) || continue
  "$p" -c 'import tkinter' 2>/dev/null && exec "$p" manager/ios6_manager.py "$@"
done
echo "iOS 6 Manager needs Python 3 with Tk (install python-tk or Xcode command line tools, or Homebrew python)." >&2
exit 1
