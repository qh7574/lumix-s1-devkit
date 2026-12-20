/* DC-S1 V2.40 (MC892) Stage-1 Card-Bootloader ABI & Memory Map SSOT (v2).
 *
 * Code, Env, Lock, BootGuard, DMA, and Stage-2 ALL live inside the verified
 * 1,384 KiB pure-0xFF RWX tail cave of 03_program.bin (0x00DF6000..0x00F50000),
 * guaranteeing ZERO collision with postboot1..5 (0x00F50000..0x01CD0000),
 * stock .data/.bss (0x026B0000..0x02E7FD04), or RTOS heap.
 *
 * Note: S1_BOOT_GUARD_VA @ 0x00DFC140 is an in-session 2-strike retry fuse
 * (resets on NAND reload / power cycle). Cross-reboot recovery on real hardware
 * is provided by removing the SD/CFexpress card (or deleting S1_DK.BIN) since
 * Stage-1 only runs post-boot on uiTSK key input and falls back to stock cleanly.
 */
#ifndef S1_STAGE1_ABI_H
#define S1_STAGE1_ABI_H

#include <stdint.h>

#define S1_DK_ABI_MAJOR        2u
#define S1_DK_ABI_MINOR        0u
#define S1_DK_HDR_MAGIC        0x4B443153u /* "S1DK" */
#define S1_DK_ENV_MAGIC        0x56453153u /* "S1EV" */
#define S1_BOOT_GUARD_MAGIC    0x47423153u /* "S1BG" */
#define S1_STAGE2_PROOF_MAGIC  0x31534B4Fu /* "OKS1" */
#define S1_BOOT_GUARD_MAX_FAIL 2u

/* Verified 03_program.bin tail-cave RWX memory map (0x00DF6000..0x00F50000) */
#define S1_PROG_BASE_VA        0x00130000u
#define S1_CAVE_START_VA       0x00DF6000u
#define S1_CAVE_END_VA         0x00F50000u

#define S1_SAFE_GATE_VA        0x00DF8000u /*  8 KiB Safe-To-Flash Hard Gate */
#define S1_LOADER_CODE_VA      0x00DFA000u /*  8 KiB Stage-1 Minimal Bootstrapper */
#define S1_LOADER_CODE_SIZE    0x00002000u
#define S1_BOOT_ENV_VA         0x00DFC000u /* 16 KiB Env (+0x000), Lock (+0x100, pre-zeroed), BootGuard (+0x140), DMA (+0x400) */
#define S1_LOADER_LOCK_VA      0x00DFC100u
#define S1_BOOT_GUARD_VA       0x00DFC140u /* 64B-aligned in-session 2-strike retry fuse (inside pure-0xFF tail cave) */
#define S1_LOADER_DMA_BUF_VA   0x00DFC400u
#define S1_LOADER_DMA_BUF_SIZE 0x00003C00u /* 15 KiB 64B-aligned DMA bounce buffer */

#define S1_MOD_LOAD_VA         0x00E00000u /* 256 KiB Stage-2 Core Slot (A:\S1_DK.BIN) */
#define S1_MOD_MAX_SIZE        0x00040000u

#define S1_LOW_TRAMP_POOL_VA   0x00E42000u /* 8 KiB Dynamic Hook Trampoline Pool */

/* Verified DC-S1 V2.40 stock firmware symbols (Thumb) */
#define S1_FW_VFS_OPEN64_VA        0x00554058u
#define S1_FW_VFS_CLOSE64_VA       0x0055420Au
#define S1_FW_VFS_READ64_VA        0x00554218u
#define S1_FW_SHA256_ONESHOT_VA    0x00614DCCu /* int32_t(const void *data, uint32_t len, uint8_t out[32]) */
#define S1_FW_UI_KEY_DISP_VA       0x00400F52u
#define S1_FW_STORAGE_RPC_READY_VA 0x026D1770u /* set to 1 by 0x0048EC58 once RPC channel is open */
#define S1_FW_UI_TICK_VA           0x026D6E2Cu /* stock UI tick in .data (reset to 0 on every dram_sleep wake!) */

/* Verified BL callsites to 0x00400F52 on uiTSK */
#define S1_SITE_UI_KEY_DISP_A      0x00403D68u
#define S1_SITE_UI_KEY_DISP_B      0x00404506u

/* Stage-1 load status codes */
#define S1_LOAD_OK             0u
#define S1_LOAD_ERR_NOT_FOUND  1u
#define S1_LOAD_ERR_BAD_HDR    2u
#define S1_LOAD_ERR_IO         3u
#define S1_LOAD_ERR_BAD_HASH   4u /* CRC32 or SHA-256 mismatch */
#define S1_LOAD_ERR_SAFE_MODE  5u
#define S1_LOAD_ERR_ENTRY_FAIL 6u
#define S1_LOAD_ERR_NOT_READY  7u

typedef struct __attribute__((packed)) S1DevKitHeader {
    uint32_t magic;        /* S1_DK_HDR_MAGIC ("S1DK") */
    uint16_t abi_major;    /* S1_DK_ABI_MAJOR (2) */
    uint16_t abi_minor;    /* S1_DK_ABI_MINOR (0) */
    uint32_t load_addr;    /* S1_MOD_LOAD_VA (0x00E00000) */
    uint32_t entry_addr;   /* Thumb entry VA (must have bit 0 set) */
    uint32_t payload_size; /* Bytes following header */
    uint32_t bss_size;     /* Zero-init bytes after payload */
    uint32_t crc32;        /* IEEE 802.3 CRC32 of payload bytes */
    uint32_t flags;        /* Reserved (0) */
    uint8_t  sha256[32];   /* FIPS 180-4 SHA-256 of payload bytes */
} S1DevKitHeader;

typedef struct S1BootGuard {
    uint32_t magic;            /* S1_BOOT_GUARD_MAGIC ("S1BG") */
    uint32_t consecutive_fail; /* Incremented BEFORE jump, cleared ONLY on return 0 */
    uint32_t total_boots;      /* Total Stage-2 launch attempts */
    uint32_t last_crc32;       /* CRC32 of last launched Stage-2 */
    uint32_t last_err;         /* Last Stage-1 load_err */
} S1BootGuard;

typedef struct S1BootstrapEnv {
    uint32_t magic;            /* S1_DK_ENV_MAGIC ("S1EV") */
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t struct_size;
    uint8_t  loaded;           /* 1 once Stage-2 returned 0 */
    uint8_t  safe_mode;        /* 1 if BootGuard tripped */
    uint8_t  drive_idx;        /* 0 = A:\ (CFB/NVMe), 1 = B:\ (SD), 2 = C:\ */
    uint8_t  load_err;         /* S1_LOAD_* */
    uint32_t probe_attempts;
    uint32_t last_open_rc;     /* Raw return code from vfs_open64 for diagnostics */
    uint32_t mod_size;
    uint32_t mod_crc32;
    int32_t  stage2_rc;
    uint32_t stage2_proof_magic; /* Set to S1_STAGE2_PROOF_MAGIC by Stage-2 */
    uint32_t stage2_runs;
    void   (*dcache_clean)(uint32_t addr, uint32_t bytes);
    void   (*dcache_clean_inv)(uint32_t addr, uint32_t bytes);
    void   (*icache_sync_smp)(uint32_t addr, uint32_t bytes);
    uint32_t (*crc32)(const uint8_t *buf, uint32_t len);
    int32_t  (*sha256)(const void *data, uint32_t len, uint8_t out[32]);
    void    *dma_bounce_buf;
    uint32_t dma_bounce_size;
    uint32_t last_probe_tick;  /* S1_FW_UI_TICK_VA snapshot for read-only dram_sleep warm-wake detection */
} S1BootstrapEnv;

typedef int (*s1_devkit_entry_fn)(volatile S1BootstrapEnv *env);

_Static_assert(sizeof(S1DevKitHeader) == 64u, "S1DevKitHeader must be 64 bytes");
_Static_assert(S1_LOADER_CODE_VA + S1_LOADER_CODE_SIZE <= S1_BOOT_ENV_VA, "Loader overlaps BootEnv");
_Static_assert(S1_LOADER_DMA_BUF_VA + S1_LOADER_DMA_BUF_SIZE <= S1_MOD_LOAD_VA, "DMA buf overlaps Mod");
_Static_assert(S1_MOD_LOAD_VA + S1_MOD_MAX_SIZE <= S1_LOW_TRAMP_POOL_VA, "Mod overlaps TrampPool");
_Static_assert(S1_BOOT_ENV_VA + sizeof(S1BootstrapEnv) <= S1_LOADER_LOCK_VA, "BootEnv overlaps Lock");
_Static_assert(S1_LOADER_LOCK_VA + 64u <= S1_BOOT_GUARD_VA, "Lock overlaps BootGuard");
_Static_assert(S1_BOOT_GUARD_VA + sizeof(S1BootGuard) <= S1_LOADER_DMA_BUF_VA, "BootGuard overlaps DMA buf");
_Static_assert(S1_LOW_TRAMP_POOL_VA < S1_CAVE_END_VA, "Layout exceeds 03_program tail cave");

#endif /* S1_STAGE1_ABI_H */
