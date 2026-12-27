# Sourced by skeuse.sh / n0ir.sh / fetch-upstream.sh. Finds the upstream checkouts.
skeuse_dir() {
  for d in "${SKEUSE_DIR:-}" "$HOME/.capy/work/SkeuseManager" "$HOME/SkeuseManager" "$REPO/third_party/SkeuseManager"; do
    [ -n "$d" ] && [ -d "$d/skeuse_installer" ] && { echo "$d"; return 0; }
  done
  echo "${SKEUSE_DIR:-$HOME/SkeuseManager}"
}
n0ir_dir() {
  for d in "${N0IR_DIR:-}" "$HOME/.capy/work/n0ir" "$HOME/n0ir" "$REPO/third_party/n0ir"; do
    [ -n "$d" ] && [ -d "$d/n0ir" ] && { echo "$d"; return 0; }
  done
  echo "${N0IR_DIR:-$HOME/n0ir}"
}
_is_olsro_kit() {
  [ -f "$1/VERSION" ] || grep -qi "Olsro" "$1/README.md" 2>/dev/null
}
# Olsro's fork (dualboot variant: single iOS 6 target, boots only into iOS 6) is preferred.
legacy_kit_dir() {
  for d in "${LEGACY_KIT_FORK_DIR:-}" "${OLSRO_KIT_DIR:-}" "$HOME/.capy/work/Legacy-iOS-Kit" "$HOME/Olsro-Legacy-iOS-Kit" "$HOME/Legacy-iOS-Kit" "$REPO/third_party/Legacy-iOS-Kit"; do
    [ -n "$d" ] && [ -f "$d/restore.sh" ] && _is_olsro_kit "$d" && { echo "$d"; return 0; }
  done
  for d in "${LEGACY_KIT_FORK_DIR:-}" "${OLSRO_KIT_DIR:-}" "$HOME/.capy/work/Legacy-iOS-Kit" "$HOME/Olsro-Legacy-iOS-Kit" "$HOME/Legacy-iOS-Kit" "$REPO/third_party/Legacy-iOS-Kit"; do
    [ -n "$d" ] && [ -f "$d/restore.sh" ] && { echo "$d"; return 0; }
  done
  echo "${LEGACY_KIT_FORK_DIR:-${OLSRO_KIT_DIR:-$HOME/.capy/work/Legacy-iOS-Kit}}"
}
# LukeZGD's upstream Legacy iOS Kit.
legacy_kit_upstream_dir() {
  for d in "${LEGACY_KIT_UPSTREAM_DIR:-}" "${LEGACY_KIT_DIR:-}" "${KIT:-}" "$HOME/Legacy-iOS-Kit" "$HOME/.capy/work/Legacy-iOS-Kit" "$REPO/third_party/Legacy-iOS-Kit"; do
    [ -n "$d" ] && [ -f "$d/restore.sh" ] && ! _is_olsro_kit "$d" && { echo "$d"; return 0; }
  done
  for d in "${LEGACY_KIT_UPSTREAM_DIR:-}" "${LEGACY_KIT_DIR:-}" "${KIT:-}" "$HOME/Legacy-iOS-Kit"; do
    [ -n "$d" ] && [ -f "$d/restore.sh" ] && { echo "$d"; return 0; }
  done
  echo "${LEGACY_KIT_UPSTREAM_DIR:-${LEGACY_KIT_DIR:-${KIT:-$HOME/Legacy-iOS-Kit}}}"
}
