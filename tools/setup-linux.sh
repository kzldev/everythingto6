#!/bin/bash
# One-time Linux setup: checks the compilers, Theos toolchain dir, Python venv and Legacy iOS Kit.
# Run from the repo root. The build needs ~30 GB free plus the IPSWs.
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
[ "$(uname -s)" = Linux ] || { echo "Linux only"; exit 1; }
for c in clang ldid make python3; do
  command -v "$c" >/dev/null || echo "missing $c: install it with apt/dnf/pacman (clang, ldid, make, python3)"
done
TBD=${THEOS:-$HOME/theos}/toolchain/linux/iphone/bin; mkdir -p "$TBD"
for t in clang ld ldid; do command -v "$t" >/dev/null && ln -sf "$(command -v "$t")" "$TBD/$t"; done
echo "theos toolchain: $TBD"
K=${KIT:-$HOME/Legacy-iOS-Kit}
[ -d "$K" ] || echo "missing Legacy iOS Kit at $K: git clone --depth 1 https://github.com/LukeZGD/Legacy-iOS-Kit \"$K\""
[ -x "$K/bin/linux/x86_64/irecovery" ] || echo "Legacy iOS Kit Linux binaries missing: run its ./restore.sh once to fetch bin/linux/x86_64"
python3 -m venv venv 2>/dev/null || true; venv/bin/pip -q install pyimg4 remotezip numpy capstone unicorn zstandard
free=$(df -BG . | awk 'NR==2{gsub(/G/,"",$4); print $4}'); [ "$free" -ge 40 ] || echo "WARNING: only ${free} GB free here; the build needs ~30 GB plus the IPSWs"
for f in ipsw/iPhone5,1_6.1.4_10B350.ipsw ipsw/iPhone6,1_10.2.1_14D27.ipsw ipsw/iPhone8,4_10.2.1_14D27.ipsw boot/keys.txt; do [ -s "$f" ] || echo "still needed: $f"; done
