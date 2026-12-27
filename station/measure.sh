#!/bin/bash
# Measurement run: wait for DFU, pwn, boot the iOS 6 chain, record one CSV row per attempt.
# The phone must be put into DFU by hand for every attempt (this script only pwns + boots).
# Usage: station/measure.sh --attempts 20 --label "M1 mini / hub / cable A" [--csv FILE] [--timeout 900]
set -uo pipefail
. "$(dirname "$0")/common.sh"
N=20; LABEL="unknown"; CSV="$LOG_DIR/measure-$(date +%Y%m%d-%H%M%S).csv"; DFU_WAIT=900
while [ $# -gt 0 ]; do
  case "$1" in
    --attempts) N=$2; shift 2;;
    --label) LABEL=$2; shift 2;;
    --csv) CSV=$2; shift 2;;
    --timeout) DFU_WAIT=$2; shift 2;;
    *) echo "usage: $0 --attempts N --label TEXT [--csv FILE] [--timeout SEC]"; exit 1;;
  esac
done
[ -f "$CSV" ] || echo "time,attempt,label,pwn_ok,pwn_ms,pwn_error,boot_ok,boot_ms,notes" > "$CSV"
echo "measure: $N attempts, label=$LABEL"
echo "  CSV: $CSV"
for i in $(seq 1 "$N"); do
  echo "[$i/$N] waiting for DFU (put the phone in DFU now)..."
  if ! wait_dfu "$DFU_WAIT"; then
    echo "$(TS),$i,$LABEL,0,,no DFU within ${DFU_WAIT}s,0,,timeout waiting for DFU" >> "$CSV"; continue
  fi
  sleep 1  # debounce
  t0=$(now_ms)
  err=""
  if pwn_once "$LOG_DIR/pwn-$i.out"; then pwn_ok=1; else pwn_ok=0; err=$(tail -1 "$LOG_DIR/pwn-$i.out" | tr ',' ';' | cut -c1-80); [ -n "$err" ] || err="gaster hung 50s (timeout)"; fi
  t1=$(now_ms); pwn_ms=$((t1 - t0))
  if [ "$pwn_ok" = 1 ]; then
    boot_ms=""; boot_ok=0; notes=""
    tb=$(now_ms)
    if SKIP_PWN=1 "$REPO_DIR/boot-ios6.sh" full > "$LOG_DIR/boot-$i.out" 2>&1; then
      if phone_booted; then boot_ok=1; notes="SpringBoard up"; else notes="chain sent, no SpringBoard"; fi
    else
      notes="boot-ios6.sh fail: $(tail -1 "$LOG_DIR/boot-$i.out" | tr ',' ';' | cut -c1-60)"
    fi
    boot_ms=$(( $(now_ms) - tb ))
  else
    boot_ok=""; boot_ms=""; notes="pwn failed"
    # A failed pwn leaves the phone in DFU: report it and go on to the next attempt.
  fi
  echo "$(TS),$i,$LABEL,$pwn_ok,$pwn_ms,$err,$boot_ok,$boot_ms,$notes" >> "$CSV"
  echo "  pwn=$pwn_ok ($pwn_ms ms) boot=$boot_ok $notes"
  if [ "$boot_ok" = 1 ]; then
    echo "  phone is running iOS 6; power it off and put it in DFU again for the next attempt"
  fi
done
echo "done: $CSV"
python3 - "$CSV" <<'PY'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
n = len(rows); p = sum(1 for r in rows if r['pwn_ok'] == '1')
b = [r for r in rows if r['pwn_ok'] == '1']; bo = sum(1 for r in b if r['boot_ok'] == '1')
print(f"pwn {p}/{n} = {100*p/n:.0f}%  boot {bo}/{len(b)} = {(100*bo/len(b)) if b else 0:.0f}%")
PY
