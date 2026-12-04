set -eu
rootfs="$(install-slices valkey-tools_valkey-check-aof)"
mkdir -p "$rootfs/tmp"
touch "$rootfs/tmp/empty.aof"
chroot "$rootfs" valkey-check-aof /tmp/empty.aof | grep -Fiq "empty"
