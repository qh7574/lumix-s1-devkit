/* DC-S1 V2.40 Stage-2 Core & .s1p Card Plugin SDK ABI (SSOT v2).
 *
 * Hardened per independent bare-metal ARMv7 hardware-safety audit:
 *   - 64-byte S1PluginHeader with IEEE CRC32 + 256-bit FIPS 180-4 SHA-256
 *   - Strict 4-byte aligned single-copy atomic SMP patching (S1_HOOK_ERR_UNALIGNED)
 *   - Verified 4-byte aligned (%4 == 0) uiTSK callsites for zero-tear SMP hooks
 */
#ifndef S1_SDK_ABI_H
#define S1_SDK_ABI_H

#include <stdint.h>
#include "../stage1-bootloader/s1_stage1_abi.h"

#define S1_SDK_ABI_MAJOR        2u
#define S1_SDK_ABI_MINOR        0u

#define S1_CORE_STATE_MAGIC     0x53433153u /* "S1CS" */
#define S1_PLUGIN_HDR_MAGIC     0x4C503153u /* "S1PL" */

/* Memory Map inside verified RWX tail cave (0x00E00000..0x00F50000) */
#define S1_CORE_STATE_VA        0x00E41000u /*  4 KiB Core telemetry & ring log */
#define S1_CORE_STATE_SIZE      0x00001000u
#define S1_LOW_TRAMP_POOL_SIZE  0x00002000u /*  8 KiB @ 0x00E42000 (256 x 32B slots) */

/* 16 x 64 KiB RWX Plugin Slots: 0x00E50000..0x00F50000 (1,024 KiB total) */
#define S1_PLUGIN_ARENA_VA      0x00E50000u
#define S1_PLUGIN_SLOT_SIZE     0x00010000u
#define S1_PLUGIN_MAX_SLOTS     16u
#define S1_PLUGIN_SLOT_VA(slot) (S1_PLUGIN_ARENA_VA + ((uint32_t)(slot) * S1_PLUGIN_SLOT_SIZE))

/* Verified 4-byte aligned (%4 == 0) DC-S1 V2.40 uiTSK BL callsites (SMP atomic 32-bit STR) */
#define S1_SITE_UI_KEY_AUX_A    0x00403D74u /* %4 == 0: BL 0x00400E8A (r0 = key_pkt) */
#define S1_SITE_UI_KEY_FILT_B   0x004044F4u /* %4 == 0: BL 0x00403B6E (r0 = key_pkt) */
#define S1_SITE_UI_KEY_POST_B   0x0040450Cu /* %4 == 0: BL 0x00400F02 (r0 = key_pkt) */

/* Live stock UI state RAM addresses */
#define S1_RAM_UI_TICK_VA       0x026D6E2Cu
#define S1_RAM_UI_ROUTE_VA      0x026C6ABCu
#define S1_RAM_UI_SELECTOR_VA   0x026C6A8Cu
#define S1_RAM_UI_MODAL_VA      0x026C6A94u

/* Hook engine error codes & limits */
#define S1_HOOK_MAX_SITES            64u
#define S1_HOOK_MAX_NODES           128u
#define S1_HOOK_INVALID_ID          (-1)

#define S1_HOOK_OK                  (0)
#define S1_HOOK_ERR_INVAL           (-1)
#define S1_HOOK_ERR_PROTECTED       (-2)
#define S1_HOOK_ERR_NOT_BL          (-3)
#define S1_HOOK_ERR_RANGE           (-4)
#define S1_HOOK_ERR_UNSAFE_PROLOGUE (-5)
#define S1_HOOK_ERR_FULL            (-6)
#define S1_HOOK_ERR_CONFLICT        (-7)
#define S1_HOOK_ERR_UNALIGNED       (-8) /* Rejected: non-4B-aligned SMP live patch hazard */

typedef int32_t S1HookId;

typedef struct __attribute__((packed)) S1PluginHeader {
    uint32_t magic;        /* S1_PLUGIN_HDR_MAGIC ("S1PL") */
    uint16_t abi_major;    /* S1_SDK_ABI_MAJOR (2) */
    uint16_t abi_minor;    /* S1_SDK_ABI_MINOR (0) */
    uint32_t load_addr;    /* Expected slot VA (S1_PLUGIN_SLOT_VA(slot)) */
    uint32_t entry_addr;   /* Thumb entry VA (bit 0 set) */
    uint32_t payload_size; /* Code+rodata+data bytes following header */
    uint32_t bss_size;     /* Zero-init bytes following payload */
    uint32_t crc32;        /* IEEE 802.3 CRC32 of payload bytes */
    uint32_t flags;        /* Reserved (0) */
    uint8_t  sha256[32];   /* FIPS 180-4 SHA-256 of payload bytes */
} S1PluginHeader;

typedef struct S1PluginSlotInfo {
    uint8_t  loaded;
    uint8_t  slot;
    uint8_t  init_rc;
    uint8_t  reserved;
    uint32_t load_addr;
    uint32_t payload_size;
    uint32_t crc32;
    uint32_t hooks_installed;
    char     name[16];
} S1PluginSlotInfo;

typedef struct S1KeyEvent {
    uint32_t seq;
    uint32_t tick;
    uint32_t word0_edge;
    uint32_t word1_edge;
    uint32_t route;
    uint32_t selector;
    uint32_t modal;
} S1KeyEvent;

#define S1_KEY_RING_SIZE 16u
#define S1_LOG_BUF_SIZE  1024u

typedef struct S1CoreState {
    uint32_t magic;
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t struct_size;
    uint32_t active_hooks;
    uint32_t active_sites;
    uint32_t plugins_loaded;
    uint32_t plugins_failed;
    uint32_t keymon_disp_calls; /* Hook #1 (KEYMON.S1P) hits on 0x00403D74 (%4==0) */
    uint32_t chain_disp_calls;  /* Hook #2 (CHAIN.S1P) chained hits on 0x00403D74 */
    uint32_t keymon_post_calls; /* Hook #3 (KEYMON.S1P) hits on 0x0040450C (%4==0) */
    uint32_t key_press_count;
    uint32_t fn1_toggles;
    uint32_t remap_armed;
    uint32_t reserved_flag;
    uint32_t last_route;
    uint32_t last_selector;
    uint32_t last_modal;
    uint32_t last_tick;
    uint32_t key_ring_head;
    S1KeyEvent key_ring[S1_KEY_RING_SIZE];
    S1PluginSlotInfo slots[S1_PLUGIN_MAX_SLOTS];
    uint32_t log_head;
    char     log_buf[S1_LOG_BUF_SIZE];
} S1CoreState;

typedef struct S1SdkApi {
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t struct_size;
    volatile S1BootstrapEnv *boot_env;
    volatile S1CoreState    *core_state;

    int      (*hook_bl)(uint32_t callsite_addr, void *replacement, S1HookId *out_id, void **next_fn_slot);
    int      (*hook_inline)(uint32_t func_addr, void *replacement, S1HookId *out_id, void **next_fn_slot);
    int      (*hook_remove)(S1HookId id);
    uint32_t (*hook_active_count)(void);
    uint32_t (*hook_site_count)(void);

    void     (*dcache_clean)(uint32_t addr, uint32_t bytes);
    void     (*dcache_clean_inv)(uint32_t addr, uint32_t bytes);
    void     (*icache_sync_smp)(uint32_t addr, uint32_t bytes);
    uint32_t (*crc32)(const uint8_t *buf, uint32_t len);
    int32_t  (*sha256)(const void *data, uint32_t len, uint8_t out[32]);

    int32_t  (*vfs_open64)(void *handle_28b, const char *path, uint32_t disp, uint32_t mode);
    int32_t  (*vfs_read64)(void *handle_28b, void *buf, uint32_t len);
    int32_t  (*vfs_close64)(void *handle_28b);

    void     (*log_str)(const char *msg);
} S1SdkApi;

typedef int (*s1_plugin_init_fn)(const S1SdkApi *api);

_Static_assert(sizeof(S1PluginHeader) == 64u, "S1PluginHeader must be 64 bytes");
_Static_assert(sizeof(S1CoreState) <= S1_CORE_STATE_SIZE, "S1CoreState exceeds 4 KiB region");
_Static_assert(S1_CORE_STATE_VA + S1_CORE_STATE_SIZE <= S1_LOW_TRAMP_POOL_VA, "CoreState overlaps TrampPool");
_Static_assert(S1_LOW_TRAMP_POOL_VA + S1_LOW_TRAMP_POOL_SIZE <= S1_PLUGIN_ARENA_VA, "TrampPool overlaps PluginArena");
_Static_assert(S1_PLUGIN_SLOT_VA(S1_PLUGIN_MAX_SLOTS) <= S1_CAVE_END_VA, "PluginArena exceeds 03_program tail cave");

#endif /* S1_SDK_ABI_H */
