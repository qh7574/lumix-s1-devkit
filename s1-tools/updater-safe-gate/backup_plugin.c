/* BACKUP.S1P (Slot 2 @ 0x00E70000): Full 512 KiB Factory EEPROM/Calibration Backup Plugin (v2).
 *
 * Hardened per independent bare-metal ARMv7 hardware-safety audit + QEMU TOCTOU discovery:
 *   1. Dumps ALL 4 live EEPROM/calibration RAM blocks (0x00150000..0x001D0000 = 512 KiB):
 *        - eep_ow_a (128 KiB) @ 0x00150000 -> file offset 0x00000
 *        - eep_ow_b (128 KiB) @ 0x00170000 -> file offset 0x20000
 *        - eep_adj  (128 KiB) @ 0x00190000 -> file offset 0x40000
 *        - eep_fix  (128 KiB) @ 0x001B0000 -> file offset 0x60000
 *   2. Zero-TOCTOU streaming snapshot: copies each 32 KiB block into a private 64B-aligned
 *      .bss bounce buffer (inside BACKUP.S1P's own 64 KiB plugin slot), updates streaming
 *      IEEE CRC32 + stock FIPS 180-4 SHA-256 (0x00614CAC/0x00614D42/0x00614D96) on that
 *      exact frozen buffer, and writes that exact buffer to disk. Immune to live RTOS updates
 *      to eep_ow_a/eep_ow_b during disk I/O!
 *   3. Appends a 64-byte "S1BK" v2 integrity footer at file offset 0x80000 (total 524,352 B).
 *   4. NEVER overwrites an existing <DRV>:\S1_BAK.BIN (probes OPEN_EXISTING first;
 *      if already present, exits cleanly with "BAK_EXISTS").
 */
#include <stdint.h>
#include "../stage2-hook-sdk/s1_sdk_abi.h"

#define S1_FW_VFS_WRITE64_VA   0x00554248u
#define S1_FW_SHA256_INIT_VA   0x00614CACu
#define S1_FW_SHA256_UPD_VA    0x00614D42u
#define S1_FW_SHA256_FIN_VA    0x00614D96u

#define VFS_DISP_CREATE_NEW    1u
#define VFS_DISP_OPEN_EXISTING 2u
#define VFS_MODE_READ_ONLY     0u
#define VFS_MODE_WRITE_ONLY    1u

#define S1_BAK_MAGIC           0x4B423153u /* "S1BK" */
#define S1_CAL_FULL_VA         0x00150000u
#define S1_CAL_FULL_SIZE       0x00080000u /* 512 KiB: eep_ow_a + eep_ow_b + eep_adj + eep_fix */
#define S1_BAK_CHUNK_SIZE      0x00008000u /* 32 KiB private DMA bounce buffer in plugin .bss */

typedef int32_t (*fw_vfs_write64_fn)(void *handle_28b, const void *buf, uint32_t len);
typedef void    (*fw_sha256_init_fn)(void *ctx_112b);
typedef void    (*fw_sha256_upd_fn)(void *ctx_112b, const void *data, uint32_t len);
typedef int32_t (*fw_sha256_fin_fn)(void *ctx_112b, uint8_t out_32b[32]);

#define FW_VFS_WRITE64 ((fw_vfs_write64_fn)(uintptr_t)(S1_FW_VFS_WRITE64_VA | 1u))
#define FW_SHA256_INIT ((fw_sha256_init_fn)(uintptr_t)(S1_FW_SHA256_INIT_VA | 1u))
#define FW_SHA256_UPD  ((fw_sha256_upd_fn)(uintptr_t)(S1_FW_SHA256_UPD_VA | 1u))
#define FW_SHA256_FIN  ((fw_sha256_fin_fn)(uintptr_t)(S1_FW_SHA256_FIN_VA | 1u))

typedef struct __attribute__((packed)) S1BackupFooter {
    uint32_t magic;              /* "S1BK" */
    uint16_t version;            /* 2 (512 KiB raw EEPROM [0..0x80000] + 64B footer) */
    uint16_t ecdsa_insn;         /* live halfword @ 0x005916BE */
    uint16_t menu_ver_insn;      /* live halfword @ 0x0021D2F4 */
    uint16_t ver_check_insn;     /* live halfword @ 0x003BD932 */
    uint16_t gate_hw0;           /* live halfword @ 0x005918E4 */
    uint16_t gate_hw1;           /* live halfword @ 0x005918E6 */
    uint32_t cal_va;             /* 0x00150000 */
    uint32_t cal_size;           /* 0x00080000 (512 KiB) */
    uint32_t payload_crc32;      /* IEEE CRC32 of exact 512 KiB written to disk */
    uint32_t boot_env_crc32;     /* IEEE CRC32 of S1BootstrapEnv */
    uint8_t  payload_sha256[32]; /* FIPS 180-4 SHA-256 of exact 512 KiB written to disk */
} S1BackupFooter;

_Static_assert(sizeof(S1BackupFooter) == 64u, "S1BackupFooter must be 64 bytes");

/* 32 KiB private 64B-aligned bounce buffer in plugin .bss (well within 64 KiB plugin slot). */
static uint8_t s_chunk[S1_BAK_CHUNK_SIZE] __attribute__((aligned(64)));

static uint32_t crc32_update(uint32_t crc, const uint8_t *buf, uint32_t len) {
    for (uint32_t i = 0u; i < len; ++i) {
        crc ^= buf[i];
        for (uint32_t b = 0u; b < 8u; ++b)
            crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
    }
    return crc;
}

static int write_exact(const S1SdkApi *api, void *handle, const uint8_t *dma_buf, uint32_t len) {
    api->dcache_clean((uint32_t)(uintptr_t)dma_buf, len);
    uint32_t done = 0u;
    while (done < len) {
        int32_t w = FW_VFS_WRITE64(handle, dma_buf + done, len - done);
        if (w <= 0) return -1;
        done += (uint32_t)w;
    }
    return 0;
}

__attribute__((section(".text.plugin_init")))
int plugin_init(const S1SdkApi *api) {
    if (!api || api->abi_major != S1_SDK_ABI_MAJOR)
        return -1;

    char path[16];
    uint8_t d = api->boot_env->drive_idx;
    path[0] = (d == 1u) ? 'B' : ((d == 2u) ? 'C' : 'A');
    path[1] = ':'; path[2] = '\\';
    const char *fn = "S1_BAK.BIN";
    uint32_t p = 3u;
    while (*fn) path[p++] = *fn++;
    path[p] = '\0';

    /* Non-destructive guard: NEVER overwrite an existing factory backup! */
    uint32_t handle[8];
    if (api->vfs_open64(handle, path, VFS_DISP_OPEN_EXISTING, VFS_MODE_READ_ONLY) == 0) {
        api->vfs_close64(handle);
        api->log_str("BAK_EXISTS");
        return 0;
    }

    if (api->vfs_open64(handle, path, VFS_DISP_CREATE_NEW, VFS_MODE_WRITE_ONLY) != 0) {
        api->log_str("BAK_OPEN_FAIL");
        return -2;
    }

    uint32_t sha_ctx[28]; /* 112-byte stock SHA-256 context */
    FW_SHA256_INIT(sha_ctx);
    uint32_t crc = 0xFFFFFFFFu;

    const volatile uint8_t *cal = (const volatile uint8_t *)(uintptr_t)S1_CAL_FULL_VA;
    int ok = 1;
    for (uint32_t off = 0u; off < S1_CAL_FULL_SIZE; off += S1_BAK_CHUNK_SIZE) {
        for (uint32_t i = 0u; i < S1_BAK_CHUNK_SIZE; ++i)
            s_chunk[i] = cal[off + i];
        crc = crc32_update(crc, s_chunk, S1_BAK_CHUNK_SIZE);
        FW_SHA256_UPD(sha_ctx, s_chunk, S1_BAK_CHUNK_SIZE);
        if (write_exact(api, handle, s_chunk, S1_BAK_CHUNK_SIZE) != 0) {
            ok = 0;
            break;
        }
    }

    if (ok) {
        S1BackupFooter ftr;
        ftr.magic          = S1_BAK_MAGIC;
        ftr.version        = 2u;
        ftr.ecdsa_insn     = *(const volatile uint16_t *)(uintptr_t)0x005916BEu;
        ftr.menu_ver_insn  = *(const volatile uint16_t *)(uintptr_t)0x0021D2F4u;
        ftr.ver_check_insn = *(const volatile uint16_t *)(uintptr_t)0x003BD932u;
        ftr.gate_hw0       = *(const volatile uint16_t *)(uintptr_t)0x005918E4u;
        ftr.gate_hw1       = *(const volatile uint16_t *)(uintptr_t)0x005918E6u;
        ftr.cal_va         = S1_CAL_FULL_VA;
        ftr.cal_size       = S1_CAL_FULL_SIZE;
        ftr.payload_crc32  = crc ^ 0xFFFFFFFFu;
        ftr.boot_env_crc32 = api->crc32((const uint8_t *)(uintptr_t)S1_BOOT_ENV_VA, sizeof(S1BootstrapEnv));
        FW_SHA256_FIN(sha_ctx, ftr.payload_sha256);

        const uint8_t *fp = (const uint8_t *)&ftr;
        for (uint32_t i = 0u; i < sizeof(ftr); ++i)
            s_chunk[i] = fp[i];
        if (write_exact(api, handle, s_chunk, (uint32_t)sizeof(ftr)) != 0)
            ok = 0;
    }

    api->vfs_close64(handle);

    if (!ok) {
        api->log_str("BAK_WRITE_FAIL");
        return -3;
    }
    api->log_str("BAK_OK");
    return 0;
}
