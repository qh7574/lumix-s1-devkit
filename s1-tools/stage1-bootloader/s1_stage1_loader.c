/* DC-S1 V2.40 Ultra-Minimal Stage-1 Card Bootstrapper @ 0x00DFA000 (v2).
 *
 * Hardened per independent bare-metal ARMv7 hardware-safety audit:
 *   - Zero-FPU, zero-.bss, < 1.5 KiB payload inside 03_program.bin 0xFF tail cave.
 *   - Pre-zeroed spinlock at 0x00DFC100 (zero initialization race on SMP).
 *   - Cortex-A7 64-byte cache-line maintenance (DCCMVAC / DCCIMVAC / ICIALLUIS / BPIALLIS).
 *   - Dual integrity verification: IEEE CRC32 + 256-bit FIPS 180-4 SHA-256 (stock 0x00614DCC).
 *   - In-session 2-strike BootGuard @ 0x00DFC140 (inside pure-0xFF cave; zero DRAM collision)
 *     increments consecutive_fail + cleans D-cache BEFORE jumping to Stage-2, and clears
 *     it ONLY after Stage-2 returns 0; >= 2 consecutive failures lock safe_mode = 1.
 */
#include <stdint.h>
#include "s1_stage1_abi.h"

static const char *const S1_DEVKIT_PATHS[3] = {
    "A:\\S1_DK.BIN",
    "B:\\S1_DK.BIN",
    "C:\\S1_DK.BIN",
};

typedef int32_t  (*fw_vfs_open64_fn)(void *handle_28b, const char *path, uint32_t disp, uint32_t mode);
typedef int32_t  (*fw_vfs_read64_fn)(void *handle_28b, void *buf, uint32_t len);
typedef int32_t  (*fw_vfs_close64_fn)(void *handle_28b);
typedef int32_t  (*fw_sha256_oneshot_fn)(const void *data, uint32_t len, uint8_t out[32]);
typedef uint32_t (*fw_ui_key_disp_fn)(void *key_pkt);

#define FW_VFS_OPEN64     ((fw_vfs_open64_fn)(uintptr_t)(S1_FW_VFS_OPEN64_VA | 1u))
#define FW_VFS_READ64     ((fw_vfs_read64_fn)(uintptr_t)(S1_FW_VFS_READ64_VA | 1u))
#define FW_VFS_CLOSE64    ((fw_vfs_close64_fn)(uintptr_t)(S1_FW_VFS_CLOSE64_VA | 1u))
#define FW_SHA256_ONESHOT ((fw_sha256_oneshot_fn)(uintptr_t)(S1_FW_SHA256_ONESHOT_VA | 1u))
#define FW_UI_KEY_DISP    ((fw_ui_key_disp_fn)(uintptr_t)(S1_FW_UI_KEY_DISP_VA | 1u))

#define VFS_DISP_OPEN_EXISTING 2u
#define VFS_MODE_READ_ONLY     0u
#define VFS_ERR_NOT_FOUND_ALT  0x8000000Fu
#define VFS_ERR_NOT_FOUND      0x80000012u

/* Cortex-A7 D-cache line size is 64 bytes */
static void ldr_dcache_clean(uint32_t addr, uint32_t bytes) {
    uint32_t p = addr & ~63u;
    uint32_t end = (addr + bytes + 63u) & ~63u;
    __asm__ volatile("dsb sy" ::: "memory");
    for (; p < end; p += 64u)
        __asm__ volatile("mcr p15, 0, %0, c7, c10, 1" :: "r"(p) : "memory");
    __asm__ volatile("dsb sy" ::: "memory");
}

/* Clean+Invalidate (DCCIMVAC, 64B stride): safe for BOTH CPU-written RPC copies and DMA! */
static void ldr_dcache_clean_inv(uint32_t addr, uint32_t bytes) {
    uint32_t p = addr & ~63u;
    uint32_t end = (addr + bytes + 63u) & ~63u;
    __asm__ volatile("dsb sy" ::: "memory");
    for (; p < end; p += 64u)
        __asm__ volatile("mcr p15, 0, %0, c7, c14, 1" :: "r"(p) : "memory");
    __asm__ volatile("dsb sy" ::: "memory");
}

static void ldr_icache_sync_smp(uint32_t addr, uint32_t bytes) {
    ldr_dcache_clean(addr, bytes);
    uint32_t z = 0u;
    __asm__ volatile(
        "mcr p15, 0, %0, c7, c1, 0\n\t" /* ICIALLUIS */
        "mcr p15, 0, %0, c7, c5, 0\n\t" /* ICIALLU   */
        "mcr p15, 0, %0, c7, c1, 6\n\t" /* BPIALLIS  */
        "mcr p15, 0, %0, c7, c5, 6\n\t" /* BPIALL    */
        "dsb sy\n\t"
        "isb"
        :: "r"(z) : "memory"
    );
}

static const uint32_t LDR_CRC32_NIB[16] = {
    0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu,
    0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
    0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu,
    0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu,
};

static uint32_t ldr_crc32(const uint8_t *buf, uint32_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0u; i < len; ++i) {
        crc ^= buf[i];
        crc = (crc >> 4) ^ LDR_CRC32_NIB[crc & 0xFu];
        crc = (crc >> 4) ^ LDR_CRC32_NIB[crc & 0xFu];
    }
    return ~crc;
}

static int32_t ldr_sha256(const void *data, uint32_t len, uint8_t out[32]) {
    return FW_SHA256_ONESHOT(data, len, out);
}

static void ldr_copy_bytes(uint8_t *dst, const uint8_t *src, uint32_t n) {
    for (uint32_t i = 0u; i < n; ++i)
        dst[i] = src[i];
}

static void ldr_zero_bytes(uint8_t *dst, uint32_t n) {
    for (uint32_t i = 0u; i < n; ++i)
        dst[i] = 0u;
}

static int ldr_mem_eq32(const uint8_t a[32], const uint8_t b[32]) {
    uint32_t diff = 0u;
    for (uint32_t i = 0u; i < 32u; ++i)
        diff |= (uint32_t)(a[i] ^ b[i]);
    return diff == 0u;
}

static volatile S1BootstrapEnv *ldr_get_env(void) {
    volatile S1BootstrapEnv *env = (volatile S1BootstrapEnv *)(uintptr_t)S1_BOOT_ENV_VA;
    if (env->magic != S1_DK_ENV_MAGIC) {
        volatile uint8_t *p = (volatile uint8_t *)env;
        for (uint32_t i = 0u; i < sizeof(S1BootstrapEnv); ++i)
            p[i] = 0u;
        env->abi_major        = S1_DK_ABI_MAJOR;
        env->abi_minor        = S1_DK_ABI_MINOR;
        env->struct_size      = (uint32_t)sizeof(S1BootstrapEnv);
        env->dcache_clean     = ldr_dcache_clean;
        env->dcache_clean_inv = ldr_dcache_clean_inv;
        env->icache_sync_smp  = ldr_icache_sync_smp;
        env->crc32            = ldr_crc32;
        env->sha256           = ldr_sha256;
        env->dma_bounce_buf   = (void *)(uintptr_t)S1_LOADER_DMA_BUF_VA;
        env->dma_bounce_size  = S1_LOADER_DMA_BUF_SIZE;
        __asm__ volatile("dmb sy" ::: "memory");
        env->magic = S1_DK_ENV_MAGIC;
        ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
    }
    return env;
}

static int32_t ldr_read_dma(void *handle_28b, uint8_t *io, uint32_t len) {
    ldr_dcache_clean_inv((uint32_t)(uintptr_t)io, len);
    int32_t n = FW_VFS_READ64(handle_28b, io, len);
    ldr_dcache_clean_inv((uint32_t)(uintptr_t)io, len);
    return n;
}

static void ldr_reset_unloaded_for_warm_wake(volatile S1BootstrapEnv *env, uint32_t cur_tick) {
    /* On real hardware dram_sleep warm wake (power switch OFF/ON without pulling
     * battery), 02_loader3 skips NAND reload of 03_program so 0x00DFC000 survives,
     * while crt0 resets stock .data/.bss (rpc_ready=0, ui_tick=0). If Stage-2 was
     * NOT loaded yet (no .text hooks installed), safely reset probe_attempts so
     * inserting a card with S1_DK.BIN works on warm wake without writing stock RAM. */
    volatile uint32_t *lock = (volatile uint32_t *)(uintptr_t)S1_LOADER_LOCK_VA;
    if (__sync_lock_test_and_set(lock, 1u) != 0u)
        return;
    if (env->magic == S1_DK_ENV_MAGIC && !env->loaded) {
        env->probe_attempts  = 0u;
        env->load_err        = S1_LOAD_OK;
        env->safe_mode       = 0u;
        env->last_probe_tick = cur_tick;
        ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
        volatile S1BootGuard *bg = (volatile S1BootGuard *)(uintptr_t)S1_BOOT_GUARD_VA;
        if (bg->magic == S1_BOOT_GUARD_MAGIC) {
            bg->consecutive_fail = 0u;
            bg->last_err         = S1_LOAD_OK;
            ldr_dcache_clean(S1_BOOT_GUARD_VA, (uint32_t)sizeof(S1BootGuard));
        }
    }
    __sync_lock_release(lock);
}

static void ldr_try_bootstrap(void) {
    volatile S1BootstrapEnv *env = (volatile S1BootstrapEnv *)(uintptr_t)S1_BOOT_ENV_VA;
    uint32_t cur_tick = *(const volatile uint32_t *)(uintptr_t)S1_FW_UI_TICK_VA;
    if (env->magic == S1_DK_ENV_MAGIC && !env->loaded && cur_tick < env->last_probe_tick) {
        ldr_reset_unloaded_for_warm_wake(env, cur_tick);
    }
    if (env->magic == S1_DK_ENV_MAGIC && (env->loaded || env->safe_mode ||
        (env->load_err == S1_LOAD_ERR_NOT_FOUND && env->probe_attempts >= 3u) ||
        env->load_err == S1_LOAD_ERR_BAD_HDR ||
        env->load_err == S1_LOAD_ERR_BAD_HASH))
        return;

    /* S1_LOADER_LOCK_VA (0x00DFC100) is pre-zeroed in the patched 03_program.bin image! */
    volatile uint32_t *lock = (volatile uint32_t *)(uintptr_t)S1_LOADER_LOCK_VA;
    if (__sync_lock_test_and_set(lock, 1u) != 0u)
        return;

    env = ldr_get_env();
    if (env->loaded || env->safe_mode) {
        __sync_lock_release(lock);
        return;
    }

    /* In-session 2-strike retry fuse @ 0x00DFC140 (inside pure-0xFF cave; zero stock DRAM collision) */
    volatile S1BootGuard *bg = (volatile S1BootGuard *)(uintptr_t)S1_BOOT_GUARD_VA;
    if (bg->magic == S1_BOOT_GUARD_MAGIC && bg->consecutive_fail >= S1_BOOT_GUARD_MAX_FAIL) {
        env->safe_mode = 1u;
        env->load_err  = S1_LOAD_ERR_SAFE_MODE;
        bg->last_err   = S1_LOAD_ERR_SAFE_MODE;
        ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
        ldr_dcache_clean(S1_BOOT_GUARD_VA, (uint32_t)sizeof(S1BootGuard));
        __sync_lock_release(lock);
        return;
    }

    env->probe_attempts++;
    env->last_probe_tick = cur_tick;
    uint8_t *io = (uint8_t *)(uintptr_t)S1_LOADER_DMA_BUF_VA;
    uint8_t last_err = S1_LOAD_ERR_NOT_READY;
    uint32_t handle[8];

    for (uint8_t d = 0u; d < 3u; ++d) {
        int32_t orc = FW_VFS_OPEN64(handle, S1_DEVKIT_PATHS[d],
                                    VFS_DISP_OPEN_EXISTING, VFS_MODE_READ_ONLY);
        if (d == 0u || orc == 0 || (uint32_t)orc == VFS_ERR_NOT_FOUND)
            env->last_open_rc = (uint32_t)orc;
        if (orc != 0) {
            if (((uint32_t)orc == VFS_ERR_NOT_FOUND || (uint32_t)orc == VFS_ERR_NOT_FOUND_ALT) &&
                last_err == S1_LOAD_ERR_NOT_READY)
                last_err = S1_LOAD_ERR_NOT_FOUND;
            continue;
        }

        int32_t got = ldr_read_dma(handle, io, (uint32_t)sizeof(S1DevKitHeader));
        if (got != (int32_t)sizeof(S1DevKitHeader)) {
            FW_VFS_CLOSE64(handle);
            last_err = S1_LOAD_ERR_BAD_HDR;
            continue;
        }

        S1DevKitHeader hdr;
        ldr_copy_bytes((uint8_t *)&hdr, io, (uint32_t)sizeof(S1DevKitHeader));

        if (hdr.magic != S1_DK_HDR_MAGIC ||
            hdr.abi_major != S1_DK_ABI_MAJOR ||
            hdr.load_addr != S1_MOD_LOAD_VA ||
            hdr.payload_size == 0u ||
            hdr.payload_size > S1_MOD_MAX_SIZE ||
            hdr.bss_size > S1_MOD_MAX_SIZE - hdr.payload_size ||
            hdr.entry_addr < S1_MOD_LOAD_VA ||
            hdr.entry_addr >= S1_MOD_LOAD_VA + hdr.payload_size ||
            !(hdr.entry_addr & 1u)) {
            FW_VFS_CLOSE64(handle);
            last_err = S1_LOAD_ERR_BAD_HDR;
            continue;
        }

        uint8_t *dst = (uint8_t *)(uintptr_t)S1_MOD_LOAD_VA;
        uint32_t rem = hdr.payload_size;
        uint32_t off = 0u;
        while (rem > 0u) {
            uint32_t chunk = (rem > S1_LOADER_DMA_BUF_SIZE) ? S1_LOADER_DMA_BUF_SIZE : rem;
            int32_t n = ldr_read_dma(handle, io, chunk);
            if (n <= 0 || (uint32_t)n > chunk) break;
            ldr_copy_bytes(dst + off, io, (uint32_t)n);
            off += (uint32_t)n;
            rem -= (uint32_t)n;
        }
        FW_VFS_CLOSE64(handle);

        if (off != hdr.payload_size) {
            last_err = S1_LOAD_ERR_IO;
            continue;
        }

        /* Dual integrity check: fast CRC32 + cryptographic 256-bit SHA-256 */
        uint32_t crc = ldr_crc32(dst, hdr.payload_size);
        uint8_t sha[32];
        if (crc != hdr.crc32 || ldr_sha256(dst, hdr.payload_size, sha) != 0 ||
            !ldr_mem_eq32(sha, hdr.sha256)) {
            last_err = S1_LOAD_ERR_BAD_HASH;
            continue;
        }

        ldr_zero_bytes(dst + hdr.payload_size, hdr.bss_size);
        ldr_icache_sync_smp(S1_MOD_LOAD_VA, hdr.payload_size + hdr.bss_size);

        if (bg->magic != S1_BOOT_GUARD_MAGIC) {
            bg->magic = S1_BOOT_GUARD_MAGIC;
            bg->consecutive_fail = 0u;
            bg->total_boots = 0u;
        }
        bg->consecutive_fail++;
        bg->total_boots++;
        bg->last_crc32 = crc;
        ldr_dcache_clean(S1_BOOT_GUARD_VA, (uint32_t)sizeof(S1BootGuard));

        env->drive_idx = d;
        env->mod_size  = hdr.payload_size;
        env->mod_crc32 = crc;
        env->load_err  = S1_LOAD_OK;
        ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));

        s1_devkit_entry_fn entry = (s1_devkit_entry_fn)(uintptr_t)hdr.entry_addr;
        int rc = entry(env);
        env->stage2_rc = rc;
        if (rc == 0) {
            bg->consecutive_fail = 0u;
            bg->last_err = S1_LOAD_OK;
            ldr_dcache_clean(S1_BOOT_GUARD_VA, (uint32_t)sizeof(S1BootGuard));
            __asm__ volatile("dmb sy" ::: "memory");
            env->loaded = 1u;
            ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
            __sync_lock_release(lock);
            return;
        }
        last_err = S1_LOAD_ERR_ENTRY_FAIL;
        bg->last_err = last_err;
        ldr_dcache_clean(S1_BOOT_GUARD_VA, (uint32_t)sizeof(S1BootGuard));
        break;
    }

    env->load_err = last_err;
    ldr_dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
    __sync_lock_release(lock);
}

__attribute__((section(".text.ldr_ui_key_boot")))
uint32_t ldr_ui_key_boot(void *key_pkt) {
    const volatile uint32_t *rpc_ready =
        (const volatile uint32_t *)(uintptr_t)S1_FW_STORAGE_RPC_READY_VA;
    if (*rpc_ready == 0u) {
        /* Early cold boot or dram_sleep warm wake before storage RPC opens:
         * if Stage-2 was never loaded, clear stale probe_attempts from prior wake. */
        volatile S1BootstrapEnv *env = (volatile S1BootstrapEnv *)(uintptr_t)S1_BOOT_ENV_VA;
        if (env->magic == S1_DK_ENV_MAGIC && !env->loaded && env->probe_attempts != 0u)
            ldr_reset_unloaded_for_warm_wake(env, 0u);
    } else {
        const volatile uint32_t *pkt = (const volatile uint32_t *)key_pkt;
        if (pkt && (pkt[1] != 0u || pkt[5] != 0u))
            ldr_try_bootstrap();
    }
    return FW_UI_KEY_DISP(key_pkt);
}
