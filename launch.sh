#!/bin/sh
# Starts iOS 6 Manager. Needs Python 3 with Tk 8.6+ (macOS's built-in Tk 8.5 draws a blank window).
cd "$(dirname "$0")" || exit 1
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin"
for c in python3.13 python3.12 python3.11 python3.10 python3 /usr/bin/python3; do
  p=$(command -v "$c" 2>/dev/null) || continue
  "$p" - <<'PY' 2>/dev/null && exec "$p" manager/ios6_manager.py "$@"
import sys, tkinter
if tkinter.TkVersion < 8.6:
    sys.exit(1)
root = tkinter.Tk()
root.destroy()
PY
done
msg="iOS 6 Manager needs a Python 3 with Tk 8.6 or newer (the built-in macOS Tk 8.5 shows a blank window).\nInstall it with: brew install python-tk\nOr use: /usr/bin/python3 ./manager/ios6_manager.py"
echo "$msg" >&2
if [ "$(uname -s)" = Darwin ] && [ ! -t 2 ]; then
  osascript -e "display dialog \"$msg\" buttons {\"OK\"} default button 1 with icon caution" >/dev/null 2>&1 &
fi
exit 1
