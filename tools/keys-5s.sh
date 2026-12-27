#!/bin/bash
# Write boot/keys.txt: the iPhone 5s (n51) iOS 10.2.1 iBSS and iBEC firmware keys (public, theapplewiki.com).
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
[ -s boot/keys.txt ] && { echo "boot/keys.txt already exists"; exit 0; }
mkdir -p boot
cat > boot/keys.txt <<'EOF'
iBSS a0b3ade4371e959ac17548f79c7cfdb8f971df001d878c46eb2e33b8b1cc9d9ca9e847ac461e6f08a179483d4313be92
iBEC df92023ba7fa380ee3e9a842d2b77df749325a6b90b40006dd5f820538414ae3bfe7a7d8b43d97ffe5799e22987b91c8
EOF
echo "wrote boot/keys.txt"
