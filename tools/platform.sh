# sourced: host tool paths and small shims shared by the scripts, so they run on Linux and macOS.
K=${KIT:-$HOME/Legacy-iOS-Kit}; TH=${THEOS:-$HOME/theos}
# USBMUX_SOCK: on macOS our own usbmuxd runs without root on this socket, so iproxy and friends must be pointed at it.
USBMUX_SOCK=${USBMUX_SOCK:-/tmp/a5s-usbmuxd.sock}
if [ "$(uname -s)" = Darwin ]; then B=$K/bin/macos; TB=$TH/toolchain/darwin/arm64/bin
else B=$K/bin/linux/x86_64; TB=$TH/toolchain/linux/iphone/bin; fi
# Preflight only: missing build tools must be installed via the preparation gate.
require_ios_sdk() {
  local sdk="$TH/sdks/iPhoneOS10.3.sdk" file
  for file in SDKSettings.plist usr/include/stdio.h usr/lib/libSystem.tbd usr/lib/system/liblaunch.tbd System/Library/Frameworks/CoreFoundation.framework/Headers/CoreFoundation.h; do
    [ -f "$sdk/$file" ] || { echo "SDK_MISSING: iPhoneOS 10.3 SDK — install in Manager preparation gate"; return 1; }
  done
  for file in clang ld ldid; do
    [ -x "$TB/$file" ] || { echo "TOOLCHAIN_MISSING: Theos $file — install in Manager preparation gate"; return 1; }
  done
}
# Wait on the actual USB transition with a wall-clock deadline, not N potentially blocking queries.
wait_5s_usb() {
  local py="$P/venv/bin/python"
  [ -x "$py" ] || py=python3
  "$py" "$P/tools/usb_mode.py" "$B/irecovery" "$1" "$2"
}
# iBSS may still enumerate as DFU. Sending iBEC promptly follows the kit's existing handoff.
# Never proceed to ramdisk/flash after a failed transfer.
send_5s_ibec() {
  local image=$1
  sleep 1
  if ! "$B/irecovery" -f "$image"; then
    echo "USB_REENUMERATING: waiting for the already selected 5s to reconnect"
    if ! wait_5s_usb any 20; then
      echo "USB_REENUMERATION_TIMEOUT: device did not reconnect after iBSS"
      return 1
    fi
    "$B/irecovery" -f "$image" || { echo "IBEC_TRANSFER_FAILED: unable to send iBEC"; return 1; }
  fi
  echo "USB_REENUMERATING: waiting for Recovery after iBEC"
  wait_5s_usb Recovery 45 || { echo "USB_REENUMERATION_TIMEOUT: Recovery not found after iBEC"; return 1; }
  sleep 2
}
# port_open N: something is listening on TCP port N on this machine
port_open() { if [ "$(uname -s)" = Darwin ]; then lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; else ss -ltn | grep -q ":$1 "; fi; }
# mfi_check: on Linux the apple_mfi_fastcharge module breaks USB while loaded
mfi_check() { [ "$(uname -s)" = Linux ] || return 0; lsmod | grep -q '^apple_mfi_fastcharge' && { echo "run: sudo modprobe -r apple_mfi_fastcharge"; exit 1; }; return 0; }
# usb_serial: USB serial of the Apple device in Recovery / ramdisk mode (05ac:0601) = the UDID iproxy -u wants
usb_serial() {
  if [ "$(uname -s)" = Darwin ]; then
    ioreg -r -c IOUSBHostDevice -l -w 0 | awk '/<class IOUSBHostDevice/{if(v==1452&&b==1537&&s!=""){print s; f=1; exit} v=b=s=""; next} /"idVendor" = /{v=$NF} /"bcdDevice" = /{b=$NF} /"USB Serial Number" = /{s=$0; sub(/^.*= "/,"",s); sub(/".*$/,"",s)} END{if(!f&&v==1452&&b==1537&&s!="")print s}'
  else
    local d; for d in /sys/bus/usb/devices/*; do [ "$(cat "$d/idVendor" 2>/dev/null)" = 05ac ] && [ "$(cat "$d/bcdDevice" 2>/dev/null)" = 0601 ] && cat "$d/serial" && return 0; done
  fi
}
# Keep each host-tool invocation bounded; no transfer is allowed until the
# intended 5s is confirmed ready. Match Legacy iOS Kit's A7 macOS ARM64 choice.
pwn_bounded() {
  local secs=$1 folder=$2 pid n=0
  shift 2
  (cd "$folder" && exec "$@") & pid=$!
  while kill -0 "$pid" 2>/dev/null && [ "$n" -lt "$secs" ]; do sleep 1; n=$((n+1)); done
  if kill -0 "$pid" 2>/dev/null; then
    kill -9 "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
    return 124
  fi
  wait "$pid"
}
pwn_phone() {
  local tries=${GASTER_TRIES:-3} secs=${GASTER_TIMEOUT:-20} i rc tool folder="$P/work/pwn-a7"
  local -a command
  tool=gaster
  command=("$B/gaster" pwn)
  if [ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = arm64 ]; then
    tool=ipwnder_lite
    secs=${PWN_TIMEOUT:-30}
    command=("$B/ipwnder" -pv)
  fi
  if [ ! -x "${command[0]}" ] || [ ! -x "$B/gaster" ]; then
    echo "PWN_TOOL_MISSING: $tool or gaster reset missing in Legacy iOS Kit"
    return 1
  fi
  mkdir -p "$folder/image3" || return 1
  echo "PWN_TOOL: $tool"
  for i in $(seq "$tries"); do
    if ! wait_5s_usb DFU 6; then
      echo "PWN_DFU_MISSING: the selected 5s is not in DFU; stop before USB transfer"
      return 1
    fi
    if pwn_bounded "$secs" "$folder" "${command[@]}"; then
      if ! pwn_bounded 15 "$folder" "$B/gaster" reset; then
        echo "PWN_RESET_FAILED: USB reset did not complete; stop before iBSS"
        return 1
      fi
      if wait_5s_usb pwnDFU 15; then
        echo "PWN_CONFIRMED: selected 5s in pwned DFU"
        return 0
      fi
      echo "PWN_UNCONFIRMED: tool returned but selected 5s pwned DFU not confirmed; stop before iBSS"
      return 1
    else
      rc=$?
      if [ "$rc" -eq 124 ]; then
        echo "$tool pwn hung (${secs}s, try $i/$tries), retrying..."
      else
        echo "$tool pwn failed (try $i/$tries), retrying..."
      fi
    fi
  done
  echo "PWN_TIMEOUT: $tool did not finish after $tries tries; re-enter DFU and try again."
  return 1
}
# bg CMD...: start a background helper that outlives the shell that started it (no setsid on macOS)
bg() { if command -v setsid >/dev/null 2>&1; then setsid "$@" >/dev/null 2>&1 </dev/null & else "$@" >/dev/null 2>&1 </dev/null & fi; }
