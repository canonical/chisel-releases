set -eu
# valkey-server_config: config file is present and non-empty.
rootfs="$(install-slices valkey-server_config)"
test -s "$rootfs/etc/valkey/valkey.conf"
grep -Fiq "port 6379" "$rootfs/etc/valkey/valkey.conf"
