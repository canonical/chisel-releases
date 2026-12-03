#!/bin/bash
#spellchecker: ignore rootfs libdrm amdgpu

build_rootfs="$(install-slices gcc_gcc libc6-dev_libs libdrm-amdgpu1_libs)"
cp marketing_name.c "$build_rootfs/"
libdir="/usr/lib/$(chroot "$build_rootfs" gcc -dumpmachine)"
chroot "$build_rootfs" gcc -rdynamic /marketing_name.c "$libdir/libdrm_amdgpu.so.1" -o /marketing_name


# TODO: this test prooved teh behaviour in 26.10 but libdm-amdgpu1 does not
#       *really* need libdrm-common_data since it can just fallback gracefully
#       as shown below.

# rootfs with just libdrm-amdgpu1_libs which comes with libdrm-common_data
rootfs="$(install-slices libdrm-amdgpu1_libs)"
cp "$build_rootfs/marketing_name" "$rootfs/"

test -f "$rootfs/usr/share/libdrm/amdgpu.ids"
test "$(chroot "$rootfs" /marketing_name)" = "AMD Radeon RX 7900 XTX"
rm "$rootfs/usr/share/libdrm/amdgpu.ids"
test "$(chroot "$rootfs" /marketing_name)" = "AMD Radeon Graphics"
