set -eu
rootfs="$(install-slices valkey-server_bins)"

# First, test just the server bin
chroot "$rootfs" valkey-server --version
chroot "$rootfs" valkey-server --help | grep -Fiq "usage"

# Next, valkey-tools_valkey-cli slice is added explicitly to actually drive the server
rootfs="$(install-slices valkey-server_bins valkey-tools_valkey-cli)"

chroot "$rootfs" valkey-server -v

# Start the server and verify it accepts commands via valkey-cli.
# LC_ALL=C avoids a locale lookup that fails in the minimal rootfs.
# On arm64 valkey-server reads /proc/self/smaps at startup and exits if it can't.
mkdir -p "$rootfs/dev" "$rootfs/tmp" "$rootfs/proc"
chmod 1777 "$rootfs/tmp"
touch "$rootfs/dev/null"
mount --bind /proc "$rootfs/proc"
server_rootfs="$rootfs"
cleanup() {
  chroot "$server_rootfs" valkey-cli -p 6399 shutdown nosave 2>/dev/null || true
  umount "$server_rootfs/proc"
}
trap cleanup EXIT
LC_ALL=C chroot "$rootfs" valkey-server --daemonize yes --port 6399 \
  --dir /tmp --logfile /dev/null --pidfile /tmp/valkey.pid
for i in $(seq 10); do
  chroot "$rootfs" valkey-cli -p 6399 ping 2>/dev/null && break
  sleep 1
done
chroot "$rootfs" valkey-cli -p 6399 ping | grep -Fiq "pong"
chroot "$rootfs" valkey-cli -p 6399 set chisel test | grep -Fiq "ok"
chroot "$rootfs" valkey-cli -p 6399 get chisel | grep -Fiq "test"
chroot "$rootfs" valkey-cli -p 6399 shutdown nosave
