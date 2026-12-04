set -eu
rootfs="$(install-slices valkey-tools_valkey-benchmark)"
chroot "$rootfs" valkey-benchmark -v
