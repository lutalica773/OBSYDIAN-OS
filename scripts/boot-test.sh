#!/usr/bin/env bash
# Boot a bootc qcow2 in QEMU (UEFI) and verify identity + baseline security as the standard user.
# Usage: boot-test.sh <disk.qcow2> <ssh-private-key> [report.json]
set -uo pipefail
DISK="${1:?disk image}"; KEY="${2:?ssh private key}"; REPORT="${3:-boot-test-report.json}"
[ -f "$DISK" ] || { echo "disk image not found: $DISK" >&2; ls -R . >&2; exit 2; }
TIMEOUT="${BOOT_TIMEOUT:-600}"; PORT="${SSH_PORT:-2222}"
OVMF_CODE="${OVMF_CODE:-/usr/share/OVMF/OVMF_CODE_4M.fd}"
OVMF_VARS_SRC="${OVMF_VARS:-/usr/share/OVMF/OVMF_VARS_4M.fd}"
WORK="$(mktemp -d)"; cp "$OVMF_VARS_SRC" "$WORK/vars.fd"; cp "$DISK" "$WORK/disk.qcow2"
ACCEL="tcg"; CPU="max"
if [ -w /dev/kvm ]; then ACCEL="kvm"; CPU="host"; fi
echo "accelerator: $ACCEL"
qemu-system-x86_64 -machine q35,accel=$ACCEL -cpu $CPU -smp 2 -m 4096 \
  -drive if=pflash,format=raw,readonly=on,file="$OVMF_CODE" \
  -drive if=pflash,format=raw,file="$WORK/vars.fd" \
  -drive file="$WORK/disk.qcow2",if=virtio,format=qcow2 \
  -nic user,model=virtio-net-pci,hostfwd=tcp::${PORT}-:22 \
  -display none -serial file:"$WORK/serial.log" -daemonize -pidfile "$WORK/qemu.pid"
cleanup() { kill "$(cat "$WORK/qemu.pid" 2>/dev/null)" 2>/dev/null || true; }
trap cleanup EXIT
SSH=(ssh -i "$KEY" -p "$PORT" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o BatchMode=yes -o LogLevel=ERROR -o ConnectTimeout=5 obsydian@127.0.0.1)
START=$(date +%s); UP=0
while [ $(( $(date +%s) - START )) -lt "$TIMEOUT" ]; do
  if "${SSH[@]}" true 2>/dev/null; then UP=1; break; fi
  sleep 5
done
BOOT_SECS=$(( $(date +%s) - START ))
declare -A R; FAIL=0
check() { # name, command, expected-regex
  local out; out="$("${SSH[@]}" "$2" 2>&1)"; local rc=$?
  if [ $rc -eq 0 ] && [[ "$out" =~ $3 ]]; then R[$1]="pass"; else R[$1]="fail: rc=$rc out=${out//\"/\'}"; FAIL=1; fi
}
neg() { # command must FAIL
  if "${SSH[@]}" "$2" >/dev/null 2>&1; then R[$1]="fail: command unexpectedly succeeded"; FAIL=1; else R[$1]="pass"; fi
}
if [ $UP -eq 1 ]; then
  check os_name        'grep ^NAME= /etc/os-release' '^NAME="OBSYDIAN OS"$'
  check upstream_noted 'grep ^OBSYDIAN_UPSTREAM_BASE= /usr/lib/os-release' 'OBSYDIAN_UPSTREAM_BASE='
  check selinux        'getenforce' '^Enforcing$'
  check usr_readonly   'findmnt -no OPTIONS -T /usr' '(^|,)ro(,|$)'
  check system_state   'systemctl is-system-running --wait' '^(running|degraded)$'
  check not_in_wheel   '! id -nG | tr " " "\n" | grep -qx wheel' '^$'
  neg   no_sudo        'sudo -n true'
else
  FAIL=1; R[ssh_reachable]="fail: no SSH within ${TIMEOUT}s"
fi
{
  echo "{"; echo "  \"accelerator\": \"$ACCEL\", \"ssh_up\": $UP, \"seconds_to_ssh\": $BOOT_SECS,"
  echo "  \"passed\": $([ $FAIL -eq 0 ] && echo true || echo false), \"checks\": {"
  first=1; for k in "${!R[@]}"; do [ $first -eq 0 ] && echo ","; printf '    "%s": "%s"' "$k" "${R[$k]}"; first=0; done
  echo; echo "  }"; echo "}"
} > "$REPORT"
cat "$REPORT"; cp "$WORK/serial.log" "${REPORT%.json}.serial.log" 2>/dev/null || true
echo "--- serial log tail ---"; tail -n 80 "$WORK/serial.log" || true
echo "--- serial log tail ---"; tail -n 80 "$WORK/serial.log" || true
exit $FAIL
