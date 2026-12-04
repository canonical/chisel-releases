set -eu
rootfs="$(install-slices valkey-tools_valkey-check-rdb)"
chroot "$rootfs" valkey-check-rdb 2>&1 | grep -Fiq "usage"
