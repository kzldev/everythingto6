#!/bin/bash
# Thin wrapper around n0ir (https://github.com/Dani-error/n0ir) for the iPod touch 6G (iPod7,1).
# Usage: tools/n0ir.sh {doctor|info|prepare|install|boot|jailbreak} [options]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
N=$(n0ir_dir)
if [ ! -d "$N/n0ir" ]; then
  echo "n0ir not found at $N (set N0IR_DIR or run tools/fetch-upstream.sh)." >&2
  exit 127
fi
export PYTHONUNBUFFERED=1
if [ -x "$N/.venv/bin/n0ir" ]; then
  exec "$N/.venv/bin/n0ir" "$@"
fi
if [ -x "$N/.venv/bin/python" ]; then
  exec env PYTHONPATH="$N${PYTHONPATH:+:$PYTHONPATH}" "$N/.venv/bin/python" -m n0ir "$@"
fi
exec env PYTHONPATH="$N${PYTHONPATH:+:$PYTHONPATH}" python3 -m n0ir "$@"
