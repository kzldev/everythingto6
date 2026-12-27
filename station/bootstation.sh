#!/bin/bash
# Boot station: wait for the iPhone 5s in DFU, pwn it (with retries), send the iOS 6 chain, confirm SpringBoard.
# Run: station/bootstation.sh   (or install the LaunchAgent: station/install-launchd.sh)
set -uo pipefail
. "$(dirname "$0")/common.sh"
LOCK="$LOG_DIR/bootstation.lock"
if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then echo "bootstation already running (pid $(cat "$LOCK"))"; exit 0; fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT
LOG="$LOG_DIR/bootstation.log"
MAX_PWN=${MAX_PWN:-3}
log() { echo "$(TS) $*" | tee -a "$LOG"; }
log "station started pid $$ ($(uname -s) $(uname -m))"
while :; do
  log "waiting for the phone in DFU (USB 05ac:1227)..."
  wait_dfu 0 || true
  sleep 1  # debounce
  log "DFU seen"
  ok=0
  for t in $(seq 1 "$MAX_PWN"); do
    log "pwn attempt $t/$MAX_PWN"
    t0=$(now_ms)
    if pwn_once "$LOG_DIR/pwn-station.out"; then ok=1; log "pwn ok ($(( $(now_ms) - t0 )) ms)"; break; fi
    log "pwn failed: $(tail -1 "$LOG_DIR/pwn-station.out" | cut -c1-120)"
    in_dfu || { log "phone left DFU"; break; }
    sleep $((t * 2))
  done
  if [ "$ok" != 1 ]; then log "pwn did not work after $MAX_PWN tries: unplug/replug the cable and enter DFU again"; continue; fi
  log "sending the iOS 6 boot chain"
  if SKIP_PWN=1 "$REPO_DIR/boot-ios6.sh" full > "$LOG_DIR/boot-station.out" 2>&1; then
    if phone_booted; then log "iOS 6 is up: SpringBoard running"; else log "chain sent, SpringBoard not confirmed"; fi
  else
    log "boot-ios6.sh failed: $(tail -1 "$LOG_DIR/boot-station.out" | cut -c1-100)"
  fi
  log "ready for the next phone (waiting for DFU)"
done
