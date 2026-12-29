# sourced: R CMD... runs CMD on the phone's SSH ramdisk. Picks the 5s when another iPhone is connected too.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/platform.sh"
# mux_socks: the usbmuxd sockets worth trying. On macOS the system usbmuxd owns the phone once the
# SSH ramdisk has booted (0x12a8), while our own usbmuxd only keeps DFU/recovery devices, so try both.
mux_socks() {
  [ -S /var/run/usbmuxd ] && echo /var/run/usbmuxd
  [ -S "$USBMUX_SOCK" ] && [ "$USBMUX_SOCK" != /var/run/usbmuxd ] && echo "$USBMUX_SOCK"
  return 0
}
R() {
  local u attempt sock
  for attempt in 1 2 3; do
    for sock in $(mux_socks); do
      pkill -f "iproxy -s 127.0.0.1 -u .* 2242:22" 2>/dev/null
      u=$(usb_serial | head -1 || true)
      [ -n "$u" ] || return 1
      bg env USBMUXD_SOCKET_ADDRESS="UNIX:$sock" "${IPROXY:-iproxy}" -s 127.0.0.1 -u "$u" 2242:22
      sleep 1
      SSHPASS=alpine "$B/sshpass" -e ssh -F /dev/null -p 2242 -o ConnectTimeout=5 -o ServerAliveInterval=15 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
        -o IdentitiesOnly=yes -o PreferredAuthentications=password -o HostKeyAlgorithms=+ssh-rsa root@127.0.0.1 "$@" && return 0
    done
    sleep 1
  done
  return 1
}
