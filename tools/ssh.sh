# sourced: R CMD... runs CMD on the phone's SSH ramdisk. Picks the 5s when another iPhone is connected too.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/platform.sh"
# mux_socks: the usbmuxd sockets worth trying. On macOS the system usbmuxd owns the phone once the
# SSH ramdisk has booted (0x12a8), while our own usbmuxd only keeps DFU/recovery devices, so try both.
mux_socks() {
  [ -S /var/run/usbmuxd ] && echo /var/run/usbmuxd
  [ -S "$USBMUX_SOCK" ] && [ "$USBMUX_SOCK" != /var/run/usbmuxd ] && echo "$USBMUX_SOCK"
  return 0
}
# Keep one verified forwarding process for the entire flash transaction.
# Probe with a read-only command before any write. A failed remote command is
# never retried once the transaction begins (stdin may have been consumed).
ssh_ramdisk() {
  local port=$1; shift
  local mux_opts=()
  if [ -n "${R_STABLE_CTL:-}" ]; then
    if [ "${R_STABLE_AUTHENTICATED:-0}" = 1 ]; then
      mux_opts=(-S "$R_STABLE_CTL" -o ControlMaster=no -o BatchMode=yes)
    else
      mux_opts=(-S "$R_STABLE_CTL" -o ControlMaster=auto -o ControlPersist=30m)
    fi
  fi
  SSHPASS=alpine "$B/sshpass" -e ssh -F /dev/null -p "$port" -o ConnectTimeout=5 -o ServerAliveInterval=15 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
        -o IdentitiesOnly=yes -o PreferredAuthentications=password -o HostKeyAlgorithms=+ssh-rsa ${mux_opts[@]+"${mux_opts[@]}"} root@127.0.0.1 "$@"
}
ssh_control_alive() {
  [ -n "${R_STABLE_CTL:-}" ] && ssh -S "$R_STABLE_CTL" -p "$R_STABLE_PORT" -O check root@127.0.0.1 >/dev/null 2>&1
}
ssh_control_close() {
  if [ -n "${R_STABLE_CTL:-}" ] && [ -S "$R_STABLE_CTL" ]; then
    ssh -S "$R_STABLE_CTL" -p "$R_STABLE_PORT" -O exit root@127.0.0.1 >/dev/null 2>&1 || true
    [ ! -S "$R_STABLE_CTL" ] || rm -f -- "$R_STABLE_CTL"
  fi
  if [ -n "${R_STABLE_CTL_DIR:-}" ]; then rmdir -- "$R_STABLE_CTL_DIR" 2>/dev/null || true; fi
  R_STABLE_CTL=; R_STABLE_CTL_DIR=; R_STABLE_AUTHENTICATED=0
}
R_stable_close() {
  ssh_control_close
  if [ -n "${R_STABLE_PID:-}" ]; then
    kill "$R_STABLE_PID" 2>/dev/null || true
    wait "$R_STABLE_PID" 2>/dev/null || true
  fi
  R_STABLE_PID=; R_STABLE_PORT=
}
R_stable_open() {
  local u sock i attempt port label
  u=$(usb_serial | head -1 || true)
  [ -n "$u" ] || return 1
  for attempt in 1 2; do
    for sock in $(mux_socks); do
      port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()') || return 1
      R_STABLE_PORT=$port
      # Private short relative socket path inside this work directory. OpenSSH
      # authenticates once; subsequent channels must reuse that live master.
      R_STABLE_CTL_DIR=$(mktemp -d ./.ios6-ssh.XXXXXX) || return 1
      R_STABLE_CTL="$R_STABLE_CTL_DIR/control"
      R_STABLE_AUTHENTICATED=0
      env USBMUXD_SOCKET_ADDRESS="UNIX:$sock" "${IPROXY:-iproxy}" -s 127.0.0.1 -u "$u" "$port:22" >/dev/null 2>&1 </dev/null &
      R_STABLE_PID=$!
      for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        kill -0 "$R_STABLE_PID" 2>/dev/null || break
        port_open "$port" && break
        sleep 0.2
      done
      if kill -0 "$R_STABLE_PID" 2>/dev/null && port_open "$port" && ssh_ramdisk "$port" : </dev/null >/dev/null && ssh_control_alive; then
        R_STABLE_AUTHENTICATED=1
        label=task; [ "$sock" != /var/run/usbmuxd ] || label=system
        echo "SSH_TRANSPORT_READY: $label" >&2
        return 0
      fi
      R_stable_close
    done
  done
  echo "SSH_TRANSPORT_UNAVAILABLE: no verified forwarding, no write attempted" >&2
  return 1
}
R() {
  local u attempt sock i
  if [ -n "${R_STABLE_PORT:-}" ]; then
    if ! kill -0 "$R_STABLE_PID" 2>/dev/null; then
      echo "SSH_TRANSPORT_LOST: stopped; no automatic write retry" >&2
      return 1
    fi
    if [ "${R_STABLE_AUTHENTICATED:-0}" != 1 ] || ! ssh_control_alive; then
      echo "SSH_TRANSPORT_LOST: authenticated session ended; no automatic write retry" >&2
      return 1
    fi
    ssh_ramdisk "$R_STABLE_PORT" "$@"
    return $?
  fi
  u=$(usb_serial | head -1 || true)
  [ -n "$u" ] || return 1
  for attempt in 1 2 3; do
    for sock in $(mux_socks); do
      pkill -f "iproxy -s 127.0.0.1 -u .* 2242:22" 2>/dev/null
      sleep 0.3
      bg env USBMUXD_SOCKET_ADDRESS="UNIX:$sock" "${IPROXY:-iproxy}" -s 127.0.0.1 -u "$u" 2242:22
      for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do port_open 2242 && break; sleep 0.2; done
      ssh_ramdisk 2242 "$@" && return 0
    done
  done
  return 1
}
