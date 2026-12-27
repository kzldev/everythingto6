#!/bin/bash
# Clone or update Skeuse Manager and n0ir (the upstream downgrade tools for the other devices).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
. "$HERE/upstream-dirs.sh"
S=${SKEUSE_DIR:-$HOME/SkeuseManager}
N=${N0IR_DIR:-$HOME/n0ir}
if [ -d "$S/.git" ]; then git -C "$S" pull --ff-only; else git clone https://github.com/KiwiOnGit/SkeuseManager "$S"; fi
if [ -d "$N/.git" ]; then git -C "$N" pull --ff-only; git -C "$N" submodule update --init --recursive; else
  git clone --recurse-submodules https://github.com/Dani-error/n0ir "$N"
fi
if [ ! -x "$N/.venv/bin/n0ir" ]; then
  python3 -m venv "$N/.venv"
  "$N/.venv/bin/pip" -q install --upgrade pip
  "$N/.venv/bin/pip" -q install -e "$N"
fi
echo "Skeuse Manager: $S"
echo "n0ir: $N (.venv ready)"
