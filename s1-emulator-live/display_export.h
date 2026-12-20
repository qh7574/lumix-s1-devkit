/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef S1_LIVE_DISPLAY_EXPORT_H
#define S1_LIVE_DISPLAY_EXPORT_H

/* Local Linux/x86_64 producer ABI, integers little endian. The owner creates,
 * allocates (posix_fallocate), and keeps a regular file of exactly FILE_BYTES
 * alive and untruncated until QEMU exits. This observer never creates a path.
 *
 * Offset  Type       Meaning
 *   0     char[8]    S1LIVE01
 *   8     u32        version = 1
 *  12     u32        header_bytes = 256
 *  16     u32        width = 1600
 *  20     u32        height = 1200
 *  24     u32        stride = 6400
 *  28     u32        pixel_format = 1: RGBA8, raw verify bytes, no transform
 *  32     u64        guest physical address of verified published frame
 *  40     u64        original GPU publication batch
 *  48     u64        sequence: 0 absent, odd writing, positive even stable
 *  56     u64        frame_bytes = 7680000
 *  64     u64        CLOCK_MONOTONIC publication nanoseconds
 *  72     char[64]   original lowercase full-frame SHA256, no trailing NUL
 * 136     byte[120]  reserved, zero
 * 256     byte[]     7680000 original frame bytes
 *
 * Reader: acquire-load seq, reject 0/odd; copy metadata and payload; acquire
 * fence and re-read seq; accept only identical even values AND matching SHA.
 * The owner samples at least every 50ms and must retain sequence 2 before the
 * next frame can replace it. Afterwards successful exports are separated by at
 * least 200ms; no queue.
 */
#include <fcntl.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define S1_LIVE_HEADER_BYTES 256u
#define S1_LIVE_FRAME_BYTES 7680000u
#define S1_LIVE_FILE_BYTES (S1_LIVE_HEADER_BYTES + S1_LIVE_FRAME_BYTES)

#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error S1 live display ABI requires a little-endian host
#endif

typedef struct S1LiveFrameHeader {
    char magic[8];
    uint32_t version, header_bytes, width, height, stride, pixel_format;
    uint64_t pa, batch, seq, frame_bytes, monotonic_ns;
    char sha256[64];
    uint8_t reserved[120];
} S1LiveFrameHeader;

_Static_assert(sizeof(S1LiveFrameHeader) == S1_LIVE_HEADER_BYTES, "header size");
_Static_assert(offsetof(S1LiveFrameHeader, seq) == 48, "sequence offset");
_Static_assert(offsetof(S1LiveFrameHeader, reserved) == 136, "reserved offset");
_Static_assert(__atomic_always_lock_free(8, 0), "shared sequence needs atomic u64");

/* The GPU publish callback is serialized by QEMU's existing device lock.
 * Errors silently disable this host observer; return/completion/fault and Guest
 * memory are never touched. Lifetime resources are reclaimed by process exit.
 */
static void s1_live_export_frame(const uint8_t *verify, uint64_t pa,
                                 uint64_t batch, const char *sha)
{
    static bool initialized;
    static int fd = -1;
    static S1LiveFrameHeader *map;
    static uint64_t sequence, last_ns;
    struct stat st;
    struct timespec now;
    uint64_t ns;
    S1LiveFrameHeader header = {
        .magic = "S1LIVE01", .version = 1,
        .header_bytes = S1_LIVE_HEADER_BYTES,
        .width = 1600, .height = 1200, .stride = 6400, .pixel_format = 1,
        .pa = pa, .batch = batch, .frame_bytes = S1_LIVE_FRAME_BYTES,
    };

    if (!initialized) {
        const char *path = getenv("S1_LIVE_FRAME_FILE");
        initialized = true;
        if (!path || !*path) {
            return;
        }
        fd = open(path, O_RDWR | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
        if (fd < 0) {
            return;
        }
        if (fstat(fd, &st) || !S_ISREG(st.st_mode) ||
            st.st_uid != geteuid() || st.st_nlink != 1 ||
            st.st_size != S1_LIVE_FILE_BYTES) {
            close(fd);
            fd = -1;
            return;
        }
        void *region = mmap(NULL, S1_LIVE_FILE_BYTES, PROT_READ | PROT_WRITE,
                            MAP_SHARED, fd, 0);
        if (region == MAP_FAILED) {
            close(fd);
            fd = -1;
            return;
        }
        map = region;
        /* Owner supplies a newly allocated, zeroed file, never a prior run. */
        if (__atomic_load_n(&map->seq, __ATOMIC_ACQUIRE)) {
            munmap(map, S1_LIVE_FILE_BYTES);
            map = NULL;
            close(fd);
            fd = -1;
            return;
        }
    }
    if (!map) {
        return;
    }
    if (clock_gettime(CLOCK_MONOTONIC, &now)) {
        return;
    }
    ns = (uint64_t)now.tv_sec * 1000000000u + now.tv_nsec;
    if (sequence && ns - last_ns < 200000000u) {
        return;
    }
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) ||
        st.st_size != S1_LIVE_FILE_BYTES) {
        munmap(map, S1_LIVE_FILE_BYTES);
        map = NULL;
        close(fd);
        fd = -1;
        return;
    }
    header.monotonic_ns = ns;
    memcpy(header.sha256, sha, sizeof(header.sha256));
    __atomic_store_n(&map->seq, sequence + 1, __ATOMIC_SEQ_CST);
    memcpy(map, &header, offsetof(S1LiveFrameHeader, seq));
    memcpy((uint8_t *)map + 56, (uint8_t *)&header + 56, 80);
    memcpy(map->reserved, header.reserved, sizeof(header.reserved));
    memcpy((uint8_t *)map + S1_LIVE_HEADER_BYTES, verify, S1_LIVE_FRAME_BYTES);
    sequence += 2;
    __atomic_store_n(&map->seq, sequence, __ATOMIC_RELEASE);
    last_ns = ns;
}
#endif
