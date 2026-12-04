set -eu
rootfs="$(install-slices valkey-tools_valkey-cli)"
chroot "$rootfs" valkey-cli -v
