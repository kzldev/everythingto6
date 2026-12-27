#!/bin/bash
# Thin wrapper around Olsro's Legacy iOS Kit fork (https://github.com/Olsro/Legacy-iOS-Kit), the dualboot variant.
# Usage: tools/legacy-ios-kit.sh {doctor|update|restore|sshrd|jailbreak|shsh|detect|versions|ipsw} [options]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
K=$(legacy_kit_dir)
export PYTHONUNBUFFERED=1
exec python3 "$HERE/lik_cli.py" --dir "$K" --repo https://github.com/Olsro/Legacy-iOS-Kit "$@"
