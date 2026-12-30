#!/bin/sh
# Starts iOS 6 Manager. Needs Python 3 with Tk 8.6+ (macOS's built-in Tk 8.5 draws a blank window).
cd "$(dirname "$0")" || exit 1
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin"
# Finder launches app bundles with a minimal PATH. Probe the version-specific
# python.org framework binaries directly: Current may point to a different
# Python and Homebrew's python3 may not have Tk installed.
if [ "$(uname -s)" = Darwin ]; then
  candidates="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 /Library/Frameworks/Python.framework/Versions/3.10/bin/python3 /Library/Frameworks/Python.framework/Versions/3.15/bin/python3"
else
  candidates=""
fi
for c in $candidates python3.13 python3.14 python3.12 python3.11 python3.10 python3 /usr/bin/python3; do
  p=$(command -v "$c" 2>/dev/null) || continue
  if "$p" - <<'PY' 2>/dev/null
import sys, tkinter
if tkinter.TkVersion < 8.6:
    sys.exit(1)
root = tkinter.Tk()
root.destroy()
PY
  then
    if [ "${1:-}" = "--check-python" ]; then printf "%s\n" "$p"; exit 0; fi
    exec "$p" manager/ios6_manager.py "$@"
  fi
done
if [ "$(uname -s)" = Darwin ]; then
  msg="iOS 6 Manager cần Python 3 + Tk 8.6 trở lên.
Cài Python 3.13 từ python.org, hoặc mở Terminal chạy:
brew install python@3.13 python-tk@3.13
Sau đó mở lại iOS 6 Manager.
Không có thao tác nào trên iPhone ở bước này."
else
  msg="iOS 6 Manager requires Python 3 and Tk 8.6 or newer.
On Ubuntu, install the python3 and python3-tk packages, then reopen the manager."
fi
echo "$msg" >&2
if [ "$(uname -s)" = Darwin ] && [ "${1:-}" != "--check-python" ] && [ ! -t 2 ]; then
  osascript -e "display dialog \"$msg\" buttons {\"OK\"} default button 1 with icon caution" >/dev/null 2>&1 &
fi
exit 1
