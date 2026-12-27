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
legacy_kit_dir() {
  for d in "${LEGACY_KIT_DIR:-}" "${KIT:-}" "$HOME/.capy/work/Legacy-iOS-Kit" "$HOME/Legacy-iOS-Kit" "$REPO/third_party/Legacy-iOS-Kit"; do
    [ -n "$d" ] && [ -f "$d/restore.sh" ] && { echo "$d"; return 0; }
  done
  echo "${LEGACY_KIT_DIR:-${KIT:-$HOME/Legacy-iOS-Kit}}"
}
