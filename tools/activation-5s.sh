#!/bin/bash
# Save or restore the iOS 6 activation data of the iPhone 5s over USB SSH (root/alpine, port 2262).
#   ./tools/activation-5s.sh save      reads /private/var/root/Library/Lockdown into work/activation/5s/
#   ./tools/activation-5s.sh restore   writes it back into a freshly flashed iOS 6 and restarts lockdownd
# Real data only: exits non-zero when the device is not reachable or has no activation record.
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
. tools/platform.sh
D=work/activation/5s
TAR=$D/activation.tar.gz
case "${1:-}" in save|restore) ;; *) echo "usage: $0 save|restore"; exit 2;; esac
. tools/ssh6.sh
S 'echo ok' 2>/dev/null | tr -d '\r' | grep -qx ok || { echo "iOS 6 SSH is not reachable on port 2262 (boot iOS 6 first)"; exit 2; }

if [ "$1" = save ]; then
  mkdir -p "$D"
  S 'cd /private/var/root/Library && tar -czf - Lockdown' > "$TAR" || { echo "reading Lockdown failed"; exit 1; }
  [ -s "$TAR" ] || { echo "empty activation archive"; exit 1; }
  tar -tzf "$TAR" >/dev/null 2>&1 || { echo "activation archive is damaged"; exit 1; }
  if tar -tzf "$TAR" | grep -qE 'Lockdown/(activation_records/activation_record\.plist|data_ark\.plist)'; then
    n=$(tar -tzf "$TAR" | wc -l | tr -d ' ')
    echo "saved activation data: $n entries -> $TAR"
    exit 0
  fi
  echo "no activation record found in the Lockdown folder"; exit 1
fi

[ -s "$TAR" ] || { echo "no saved activation archive at $TAR"; exit 1; }
S 'cat > /tmp/act.tar.gz' < "$TAR"
S 'cd /private/var/root/Library && umask 077 && tar -xzf /tmp/act.tar.gz && chown -R root:wheel Lockdown && rm -f /tmp/act.tar.gz'
if S 'ls /private/var/root/Library/Lockdown/activation_records/activation_record.plist >/dev/null 2>&1 || ls /private/var/root/Library/Lockdown/data_ark.plist >/dev/null 2>&1';
then
  S 'killall lockdownd 2>/dev/null; killall SpringBoard 2>/dev/null; true' || true
  echo "activation data restored"
  exit 0
fi
echo "restore could not be verified"; exit 1
