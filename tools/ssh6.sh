# sourced: S CMD... runs CMD on the booted iOS 6 phone (root/alpine, over USB only). One shared connection.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/platform.sh"; S6=${XDG_RUNTIME_DIR:-/tmp}/ios6-5s.sock
SO=(-F /dev/null -p 2262 -o ConnectTimeout=40 -o ServerAliveInterval=15 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o IdentitiesOnly=yes -o PreferredAuthentications=password,keyboard-interactive -o HostKeyAlgorithms=+ssh-rsa -o KexAlgorithms=+diffie-hellman-group14-sha1,diffie-hellman-group1-sha1 -o Ciphers=+aes128-cbc,aes256-cbc -o MACs=+hmac-sha1 -o ControlMaster=auto -o ControlPath="$S6" -o ControlPersist=20m)
# On some Macs the private usbmuxd sees the phone in DFU/ramdisk but not after iOS 6 starts; try both sockets.
S() {
  local sock
  for sock in "$USBMUX_SOCK" /var/run/usbmuxd; do
    [ -S "$sock" ] || continue
    if ! port_open 2262 || ! SSHPASS=alpine "$B/sshpass" -e ssh -n "${SO[@]}" root@127.0.0.1 true 2>/dev/null; then
      pkill -f "iproxy -s 127.0.0.1 2262:22" 2>/dev/null; sleep 1
      bg env USBMUXD_SOCKET_ADDRESS="UNIX:$sock" "${IPROXY:-iproxy}" -s 127.0.0.1 2262:22; sleep 1
    fi
    SSHPASS=alpine "$B/sshpass" -e ssh "${SO[@]}" root@127.0.0.1 "$@" && return 0
  done
  return 1
}
