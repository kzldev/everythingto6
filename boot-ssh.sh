#!/bin/bash
# Boot the iOS 12 SSH ramdisk on the iPhone 5s and wait for SSH on localhost:2242 (root/alpine).
#   ./boot-ssh.sh check    storage forced read-only by the driver (nand-readonly=1)
#   ./boot-ssh.sh install  storage writable; booting alone writes nothing
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd); . "$P/tools/platform.sh"; M=${1:-check}; cd "$P/boot/ssh"
case $M in check|install) ;; *) echo "usage: $0 check|install"; exit 1;; esac
for f in iBSS iBEC.$M RestoreRamdisk DeviceTree Trustcache Kernelcache; do [ -s $f.img4 ] || { echo "missing boot/ssh/$f.img4"; exit 1; }; done
mfi_check

# Wait for the phone to be in DFU mode (like Legacy iOS Kit): up to 3 minutes.
if ! "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU'; then
  echo "Waiting for the phone in DFU mode: hold Power+Home ~10 s, release Power, keep Home ~10 s more..."
  for i in $(seq 180); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU' && { echo "DFU detected"; break; }; sleep 1; done
fi
"$P/usb-ssh.sh"   # ask for sudo now, not in the middle
q=$("$B/irecovery" -q 2>&1 || true); echo "$q" | grep -E '^(MODE|PRODUCT|MODEL|CPID):' || true
grep -q 'MODE: DFU' <<<"$q" || { echo "The phone is not in DFU mode."; exit 1; }
grep -qi 'CPID: 0x8960' <<<"$q" && grep -qi 'n51ap' <<<"$q" || { echo "Not an iPhone6,1 (n51ap), refusing."; exit 1; }
if [ "${SKIP_PWN:-0}" != 1 ]; then pwn_phone; fi
for i in $(seq 20); do "$B/irecovery" -q >/dev/null 2>&1 && break; sleep 0.5; done
echo "[1/6] iBSS"
ok=0
for i in 1 2 3; do "$B/irecovery" -f iBSS.img4 && ok=1 && break; sleep 1; done
[ "$ok" = 1 ] || { echo "iBSS upload failed: replug the phone in DFU mode and try again"; exit 1; }
for i in $(seq 30); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: Recovery' && break; sleep 1; done; sleep 1
echo "[2/6] iBEC ($M)"; "$B/irecovery" -f iBEC.$M.img4 || true
for i in $(seq 60); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: Recovery' && break; [ "$i" = 60 ] && { echo "iBEC did not come up; replug and retry from DFU"; exit 1; }; sleep 1; done; sleep 2
echo "[3/6] ramdisk (140 MB)"; "$B/irecovery" -f RestoreRamdisk.img4; "$B/irecovery" -c ramdisk
echo "[4/6] DeviceTree"; "$B/irecovery" -f DeviceTree.img4; "$B/irecovery" -c devicetree
echo "[5/6] Trustcache"; "$B/irecovery" -f Trustcache.img4; "$B/irecovery" -c firmware
echo "[6/6] kernel"; "$B/irecovery" -f Kernelcache.img4; "$B/irecovery" -c bootx || true
. "$P/tools/ssh.sh"; T0=$(date +%s); echo "waiting for SSH (first boot of the ramdisk takes 2-3 minutes)"
DEADLINE=$(( T0 + 420 ))
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  out=$(R 'echo ok' 2>/dev/null || true)
  case "$out" in *ok*) echo "SSH is up after $(( $(date +%s) - T0 ))s"; exit 0;; esac
  sleep 2
done
echo "SSH did not come up after $(( $(date +%s) - T0 ))s"; exit 1
