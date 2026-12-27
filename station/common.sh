# shellcheck shell=bash
# Shared helpers for the iPhone 5s iOS 6 boot station.
STATION_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd "$STATION_DIR/.." && pwd)
. "$REPO_DIR/tools/platform.sh"
LOG_DIR=${STATION_LOG_DIR:-$REPO_DIR/work/station}
mkdir -p "$LOG_DIR"
TS() { date '+%Y-%m-%d %H:%M:%S'; }
now_ms() { python3 -c 'import time; print(int(time.time() * 1000))'; }
in_dfu() { "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU'; }
wait_dfu() { # wait_dfu SECONDS (0 = forever); prints when DFU shows up
  local end=0; [ "${1:-0}" -gt 0 ] && end=$(( $(date +%s) + $1 ))
  while :; do
    if in_dfu; then return 0; fi
    [ "$end" -gt 0 ] && [ "$(date +%s)" -ge "$end" ] && return 1
    sleep 0.5
  done
}
phone_booted() { # 0 when iOS 6 is up and SpringBoard is running over SSH
  ( port_open 2262 || true
    . "$REPO_DIR/tools/ssh6.sh"
    S 'ps -e | grep -q "[S]pringBoard"' >/dev/null 2>&1 )
}
pwn_once() { # pwn_once LOGFILE -> 0 ok, 1 failed; writes the gaster output to LOGFILE
  timeout 50 "$B/gaster" pwn > "$1" 2>&1
  local rc=$?
  grep -q 'Now you can boot untrusted images' "$1" && return 0
  return 1
}
