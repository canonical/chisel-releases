#!/bin/bash
#spellchecker: ignore rootfs libdrm amdgpu

rootfs="$(install-slices libdrm-amdgpu1_libs)"

# The multiarch directory and the dynamic loader's name differ per arch.
lib="$(find "$rootfs" -maxdepth 4 -path "*/lib/*-linux-*/libdrm_amdgpu.so.1.*" -print -quit)"
loader="$(find "$rootfs" -maxdepth 4 -path "*/lib/*-linux-*/ld*.so.*" -print -quit)"
test -n "$lib"
test -n "$loader"

# The soname symlink points at the library.
test "$(readlink "$(dirname "$lib")/libdrm_amdgpu.so.1")" = "$(basename "$lib")"

# Have the dynamic loader resolve every shared library libdrm_amdgpu links
# against; it fails if any is missing.
output="$(chroot "$rootfs" "${loader#"$rootfs"}" --list "${lib#"$rootfs"}")"
echo "$output"
grep -Fq "libdrm.so.2" <<<"$output"
