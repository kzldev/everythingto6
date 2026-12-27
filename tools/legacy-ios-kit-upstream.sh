#!/bin/bash
# Thin wrapper around LukeZGD's Legacy iOS Kit (https://github.com/LukeZGD/Legacy-iOS-Kit).
# Usage: tools/legacy-ios-kit-upstream.sh {doctor|update|restore|sshrd|jailbreak|shsh|detect|versions|ipsw} [options]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
K=$(legacy_kit_upstream_dir)
export PYTHONUNBUFFERED=1
exec python3 "$HERE/lik_cli.py" --dir "$K" --repo https://github.com/LukeZGD/Legacy-iOS-Kit "$@"
