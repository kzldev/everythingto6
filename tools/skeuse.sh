#!/bin/bash
# Thin headless wrapper around Skeuse Manager (https://github.com/KiwiOnGit/SkeuseManager).
# Usage: tools/skeuse.sh {doctor|build|install|boot|check|update} <se|6s|6splus> [--ios 6|7] [--yes]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
S=$(skeuse_dir)
if [ ! -f "$S/skeuse_installer.py" ]; then
  echo "Skeuse Manager not found at $S (set SKEUSE_DIR or run tools/fetch-upstream.sh)." >&2
  exit 127
fi
export PYTHONUNBUFFERED=1
exec python3 "$HERE/skeuse_cli.py" --dir "$S" "$@"
