#!/bin/bash
# Thin wrapper around Legacy iOS Kit (https://github.com/LukeZGD/Legacy-iOS-Kit) for the iPhone 5s.
# Usage: tools/legacy-ios-kit.sh {doctor|update|restore|sshrd|jailbreak|shsh} [options]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
K=$(legacy_kit_dir)
export PYTHONUNBUFFERED=1
exec python3 "$HERE/lik_cli.py" --dir "$K" "$@"
