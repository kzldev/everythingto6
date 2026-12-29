# sourced: R CMD... runs CMD on the phone's SSH ramdisk. Picks the 5s when another iPhone is connected too.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/platform.sh"
R() {
  local u attempt
  for attempt in 1 2 3; do
    if ! port_open 2242; then
      u=$(usb_serial | head -1 || true)
      [ -n "$u" ] || return 1
      bg env USBMUXD_SOCKET_ADDRESS="UNIX:$USBMUX_SOCK" "${IPROXY:-iproxy}" -s 127.0.0.1 -u "$u" 2242:22; sleep 1
    fi
    SSHPASS=alpine "$B/sshpass" -e ssh -F /dev/null -p 2242 -o ConnectTimeout=5 -o ServerAliveInterval=15 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
      -o IdentitiesOnly=yes -o PreferredAuthentications=password -o HostKeyAlgorithms=+ssh-rsa root@127.0.0.1 "$@" && return 0
    # a bridge left over from an earlier boot accepts TCP then hangs up: restart it and try again
    pkill -f "iproxy -s 127.0.0.1 -u .* 2242:22" 2>/dev/null
    sleep 1
  done
  return 1
}
