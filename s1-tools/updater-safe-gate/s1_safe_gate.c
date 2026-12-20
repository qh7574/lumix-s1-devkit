/* DC-S1 V2.40 (MC892) On-Camera Safe-To-Flash Hard Gate v2 @ 0x00DF8000 (8 KiB Cave).
 *
 * Hardened per dual independent bare-metal ARMv7 hardware-safety audits:
 *   1. Verifies stock SHA-256 verification flag [sp + 0xF4] == 1 (closes eep_fix+0x1A bypass!).
 *   2. Verifies ALL 52 non-program partitions' 32B SHA-256 (100% parity with PC validator:
 *      24 HARD_LOCK + 28 RESTRICTED; only [3] program is editable on normal menu update!).
 *   3. Verifies table tail 8B zero padding (file 0x15F8..0x1600 == pkg_base + 0x13F8..0x1400).
 *   4. Verifies 15 zero-gap, zero-truncation 03_program.bin protected regions (>1.0 MiB)
 *      via stock one-shot SHA-256 (0x00614DCC).
 *   5. Verifies exact switches: 0x005916BE (0xD021|0xE023), 0x0021D2F2==0x2901 guard +
 *      0x0021D2F4 (0xD100|0xBF00), 0x003BD932 (0xDA0B|0xBF00), and exact Gate hook
 *      0x005918E4 (stock 0x23649842 OR exact B.W 0x00DF8000 0x9B8CF066 WITH non-0xFF cave!).
 *   6. Pure Thumb-2 LDR PC exits (0x005918E9 pass / 0x005918A7 reject, zero ARM veneers, 0 bytes written to NAND).
 *   7. Protects BOTH Menu AND Channel-4 (MC892.upd) body NAND flashes (only accessory lens/grip
 *      LR 0x00225FE7 passes through, since official stock V2.40 already passes s1_gate_verify()!).
 */
#include <stdint.h>
#include "s1_v24_gate_table.h"

#define S1_LR_ACCESSORY_UPD  0x00225FE7u

#define S1_VA_MENU_VER_GUARD 0x0021D2F2u
#define S1_VA_MENU_VER_CHECK 0x0021D2F4u
#define S1_VA_VER_CHECK      0x003BD932u
#define S1_VA_ECDSA_SKIP     0x005916BEu
#define S1_VA_GATE_SITE      0x005918E4u
#define S1_VA_GATE_CAVE      0x00DF8000u
#define S1_PROG_BASE_VA      0x00130000u

#define S1_STOCK_GATE_WORD   0x23649842u
#define S1_EXACT_GATE_BW     0x9B8CF066u /* Thumb-2 B.W 0x00DF8000 from 0x005918E4 */

#ifdef S1_GATE_HOST_TEST
extern void host_sha256(const uint8_t *data, uint32_t len, uint8_t out[32]);
static int32_t gate_sha256(const uint8_t *data, uint32_t len, uint8_t out[32]) {
    host_sha256(data, len, out);
    return 0;
}
#else
typedef int32_t (*fw_sha256_oneshot_fn)(const void *data, uint32_t len, uint8_t out[32]);
#define FW_SHA256_ONESHOT ((fw_sha256_oneshot_fn)(uintptr_t)(0x00614DCCu | 1u))
static int32_t gate_sha256(const uint8_t *data, uint32_t len, uint8_t out[32]) {
    return FW_SHA256_ONESHOT(data, len, out);
}
#endif

static uint32_t rd_le32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint16_t rd_le16(const uint8_t *p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static int mem_eq(const uint8_t *a, const uint8_t *b, uint32_t n) {
    uint32_t diff = 0u;
    for (uint32_t i = 0u; i < n; ++i)
        diff |= (uint32_t)(a[i] ^ b[i]);
    return diff == 0u;
}

static int is_valid_bcd16(uint16_t v) {
    if (v == 0u || v > 0x9999u) return 0;
    for (uint32_t s = 0u; s < 16u; s += 4u)
        if (((v >> s) & 0xFu) > 9u) return 0;
    return 1;
}

/* Returns 0 on SAFE TO FLASH, non-zero error code on REJECT. */
int s1_gate_verify(const uint8_t *tbl_ptr, const uint8_t *pkg_base, uint32_t sha_flag) {
    if (!tbl_ptr || !pkg_base)
        return 1;
    /* 0. Stock SHA-256 verification loop MUST have run ([sp + 0xF4] == 1)! */
    if (sha_flag != 1u)
        return 9;
    /* 1. Verify tbl_ptr == pkg_base + 0xE8 */
    if (tbl_ptr != pkg_base + 0xE8u)
        return 2;

    /* 2. Inner header @ pkg_base + 0xA0 (file 0x2A0..0x2EC) + 8B tail padding */
    const uint8_t *ih = pkg_base + 0xA0u;
    if (!mem_eq(ih, S1_V24_HDR_A_28B, 28u))
        return 3;
    if (!mem_eq(ih + 0x20u, S1_V24_HDR_B_32B, 32u))
        return 4;
    uint16_t v0 = rd_le16(ih + 0x1Cu);
    uint16_t v1 = rd_le16(ih + 0x1Eu);
    if (v0 != v1 || !is_valid_bcd16(v0))
        return 5;
    if (rd_le32(ih + 0x40u) != 0x00001400u ||
        rd_le32(ih + 0x44u) != 0x0560A800u ||
        rd_le32(ih + 0x48u) != S1_V24_COMP_COUNT)
        return 6;
    /* Table ends at pkg_base + 0xEC + 53 * 0x5C = pkg_base + 0x13F8; next 8B must be 0 */
    for (uint32_t z = 0x13F8u; z < 0x1400u; ++z)
        if (pkg_base[z] != 0u) return 7;

    /* 3. Verify all 53 component records' immutable metadata + ALL 52 non-program SHA-256s! */
    const uint8_t *rec_base = tbl_ptr + 4u;
    for (uint32_t i = 0u; i < S1_V24_COMP_COUNT; ++i) {
        const uint8_t *rec = rec_base + i * 0x5Cu;
        const S1GateCompRef *ref = &S1_V24_COMP_REFS[i];
        if (!mem_eq(rec, ref->meta28, 28u))
            return 10 + (int)i;
        for (uint32_t z = 0x4Cu; z < 0x5Cu; ++z)
            if (rec[z] != 0u) return 100 + (int)i;
        /* Lock ALL 52 non-program partitions (idx != 3): 100% PC-validator parity! */
        if (ref->lock_sha) {
            if (!mem_eq(rec + 0x1Cu, ref->sha256, 32u))
                return 200 + (int)i;
        }
    }

    /* 4. Verify all 10 runtime header magics in decrypted DRAM */
    for (uint32_t m = 0u; m < S1_V24_MAGIC_COUNT; ++m) {
        const S1GateMagicRef *mr = &S1_V24_MAGIC_REFS[m];
        const uint8_t *part_data = pkg_base + mr->rel_off;
        if (!mem_eq(part_data + mr->hdr_off, mr->bytes, mr->len))
            return 300 + (int)m;
    }

    /* 5. Verify all 15 zero-gap 03_program.bin protected regions (>1.0 MiB) */
    const uint8_t *prog = pkg_base + S1_V24_PROG_REL_OFF;
    uint8_t digest[32];
    for (uint32_t r = 0u; r < S1_V24_PROG_REGION_COUNT; ++r) {
        const S1GateRegionRef *rr = &S1_V24_PROG_REGIONS[r];
        if (gate_sha256(prog + rr->off, rr->len, digest) != 0)
            return 450 + (int)r;
        if (!mem_eq(digest, rr->sha256, 32u))
            return 400 + (int)r;
    }

    /* 6. Strict updater switch & Gate-cave integrity verification */
    uint16_t ecdsa_hw = rd_le16(prog + (S1_VA_ECDSA_SKIP - S1_PROG_BASE_VA));
    if (ecdsa_hw != 0xD021u && ecdsa_hw != 0xE023u)
        return 501;

    uint16_t menu_guard = rd_le16(prog + (S1_VA_MENU_VER_GUARD - S1_PROG_BASE_VA));
    uint16_t menu_ver   = rd_le16(prog + (S1_VA_MENU_VER_CHECK - S1_PROG_BASE_VA));
    if (menu_guard != 0x2901u || (menu_ver != 0xD100u && menu_ver != 0xBF00u))
        return 502;

    uint16_t ver_hw = rd_le16(prog + (S1_VA_VER_CHECK - S1_PROG_BASE_VA));
    if (ver_hw != 0xDA0Bu && ver_hw != 0xBF00u)
        return 503;

    uint32_t gate_w = rd_le32(prog + (S1_VA_GATE_SITE - S1_PROG_BASE_VA));
    if (gate_w == S1_STOCK_GATE_WORD) {
        /* Removing the gate cleanly back to stock is allowed */
    } else if (gate_w == S1_EXACT_GATE_BW) {
        /* Keeping/upgrading gate MUST have non-0xFF code at 0x00DF8000! */
        uint32_t cave_w0 = rd_le32(prog + (S1_VA_GATE_CAVE - S1_PROG_BASE_VA));
        if (cave_w0 == 0xFFFFFFFFu)
            return 504;
    } else {
        return 505;
    }

    return 0;
}

#ifndef S1_GATE_HOST_TEST
/* Naked entry stub @ 0x00DF8000 (entered via B.W from 0x005918E4).
 * At entry:
 *   [sp + 0x0E4] = pkg_base (DRAM decrypted package base)
 *   [sp + 0x0F4] = sha_flag (must be 1)
 *   [sp + 0x108] = tbl_ptr  (pkg_base + 0xE8)
 *   [sp + 0x13C] = saved LR of 0x00591474
 *
 * Security policy: ONLY accessory (lens/grip) updater LR 0x00225FE7 bypasses
 * body NAND gate. Both normal Menu updates AND Channel-4 (MC892.upd) emergency
 * recovery MUST pass s1_gate_verify() (official stock V2.40 returns rc == 0).
 */
__attribute__((naked, section(".text.s1_safe_gate_entry")))
void s1_safe_gate_entry(void) {
    __asm__ volatile(
        "ldr.w r0, [sp, #0x13c]\n\t"
        "bic   r0, r0, #0x80000000\n\t"
        "ldr   r3, 1f\n\t"              /* S1_LR_ACCESSORY_UPD (0x00225FE7) */
        "cmp   r0, r3\n\t"
        "beq   .Lpass\n\t"

        "push  {r1, r2, r4-r12, lr}\n\t" /* 12 regs = 0x30 bytes (8B aligned) */
        "ldr.w r0, [sp, #0x138]\n\t"     /* 0x108 + 0x30 = tbl_ptr */
        "ldr.w r1, [sp, #0x114]\n\t"     /* 0x0E4 + 0x30 = pkg_base */
        "ldr.w r2, [sp, #0x124]\n\t"     /* 0x0F4 + 0x30 = sha_flag */
        "bl    s1_gate_verify\n\t"
        "cmp   r0, #0\n\t"
        "pop   {r1, r2, r4-r12, lr}\n\t"
        "bne   .Lreject\n\t"

        ".Lpass:\n\t"
        "ldr   r0, [sp, #264]\n\t"       /* Replaced stock insn 1 @ 0x005918E4 */
        "movs  r3, #100\n\t"             /* Replaced stock insn 2 @ 0x005918E6 */
        "ldr.w pc, 2f\n\t"               /* Pure Thumb-2 exit -> 0x005918E8 (zero veneers) */

        ".Lreject:\n\t"
        "ldr.w pc, 3f\n\t"               /* Pure Thumb-2 exit -> 0x005918A6 (r6=0x80000066) */

        ".balign 4\n\t"
        "1: .word 0x00225FE7\n\t"
        "2: .word 0x005918E9\n\t"        /* 0x005918E8 | 1 (Thumb) */
        "3: .word 0x005918A7\n\t"        /* 0x005918A6 | 1 (Thumb) */
    );
}
#endif
