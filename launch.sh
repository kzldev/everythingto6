#!/bin/sh
# Starts iOS 6 Manager. Needs Python 3 with a working Tk (macOS system or Homebrew Python).
cd "$(dirname "$0")" || exit 1
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin"
for c in python3.13 python3.12 python3.11 python3.10 python3 /usr/bin/python3; do
  p=$(command -v "$c" 2>/dev/null) || continue
  "$p" -c 'import tkinter; tkinter.Tk().destroy()' 2>/dev/null && exec "$p" manager/ios6_manager.py "$@"
done
msg="iOS 6 Manager needs a Python 3 with a working Tk (Tkinter).
Install it with: brew install python-tk
Or use the system Python: /usr/bin/python3 ./manager/ios6_manager.py"
echo "$msg" >&2
if [ "$(uname -s)" = Darwin ] && [ ! -t 2 ]; then
  osascript -e "display dialog \"$msg\" buttons {\"OK\"} default button 1 with icon caution" >/dev/null 2>&1 &
fi
exit 1
