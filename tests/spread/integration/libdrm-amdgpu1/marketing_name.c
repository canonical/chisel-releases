// Print the marketing name libdrm_amdgpu resolves for a fake RX 7900 XTX.
//
// There is no GPU here, so this binary overrides the libdrm.so.2 calls that
// amdgpu_device_initialize() makes and pretends to be one. The few declarations
// needed are inlined, since the build rootfs has no libdrm headers.
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef struct amdgpu_device *amdgpu_device_handle;
int amdgpu_device_initialize(int fd, uint32_t *major, uint32_t *minor, amdgpu_device_handle *dev);
const char *amdgpu_get_marketing_name(amdgpu_device_handle dev);

// Leading fields of drmVersion, the only ones libdrm_amdgpu reads.
struct drm_version { int major, minor, patchlevel; };
static struct drm_version version = {.major = 3};
struct drm_version *drmGetVersion(int fd) { return &version; }
void drmFreeVersion(struct drm_version *v) {}

int drmGetNodeTypeFromFd(int fd) { return 2; } // DRM_NODE_RENDER

// Answers DRM_AMDGPU_INFO queries, struct drm_amdgpu_info in amdgpu_drm.h.
int drmCommandWrite(int fd, unsigned long index, void *data, unsigned long size) {
    struct { uint64_t ptr; uint32_t size, query; } *req = data;
    uint32_t *out = (uint32_t *)(uintptr_t)req->ptr;
    memset(out, 0, req->size);
    if (req->query == 0x00) { // AMDGPU_INFO_ACCEL_WORKING
        out[0] = 1;
    } else if (req->query == 0x16) { // AMDGPU_INFO_DEV_INFO
        out[0] = 0x744C; // device_id \ amdgpu.ids:
        out[3] = 0xC8;   // pci_rev   / 744C, C8, AMD Radeon RX 7900 XTX
    }
    return 0;
}

int main(void) {
    uint32_t major, minor;
    amdgpu_device_handle dev;
    // any fd will do, the fakes above never touch it
    if (amdgpu_device_initialize(open("/", O_RDONLY), &major, &minor, &dev))
        return 1;
    puts(amdgpu_get_marketing_name(dev));
    return 0;
}
