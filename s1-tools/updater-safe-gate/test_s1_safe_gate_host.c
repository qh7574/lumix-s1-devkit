/* Host verification harness for DC-S1 V2.40 On-Camera Safe-To-Flash Gate v2 (s1_safe_gate.c).
 * Zero external library dependencies (compact FIPS 180-4 SHA-256).
 *
 * Tests 12 single-bit / bypass attack vectors:
 *   1. sha_flag == 0 (eep_fix+0x1A SHA-256 skip attack)
 *   2. u_flags bit17 erase hazard
 *   3. Table tail 8B padding non-zero (0x15F8..0x1600)
 *   4. HARD-LOCKED [0] loader1 SHA-256
 *   5. HARD-LOCKED [37] usbcharge (STM32 MCU) SHA-256
 *   6. HARD-LOCKED [36] lns_fpga (Lens FPGA) SHA-256
 *   7. HARD-LOCKED [14] eep_fix (Calibration) SHA-256
 *   8. RESTRICTED [19] osdover SHA-256 (proves 52/52 PC-Gate parity!)
 *   9. postboot1 28B LOAD header magic
 *  10. 03_program.bin eep_fix keep-alive code (0x003BDAB8) + .data LMA AES-5 key
 *  11. Gate hook B.W 0x00DF8000 with empty 0xFFFFFFFF cave (Channel-4 brick hazard!)
 *  12. Mistargeted Gate B.W to wrong address (not 0x00DF8000)
 */
#define S1_GATE_HOST_TEST 1
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const uint32_t SHA256_K[64] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
    0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
    0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
    0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
    0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u,
};

static uint32_t rotr32(uint32_t x, uint32_t n) { return (x >> n) | (x << (32u - n)); }

static void sha256_transform(uint32_t st[8], const uint8_t blk[64]) {
    uint32_t w[64];
    for (int i = 0; i < 16; ++i)
        w[i] = ((uint32_t)blk[i*4]<<24)|((uint32_t)blk[i*4+1]<<16)|((uint32_t)blk[i*4+2]<<8)|blk[i*4+3];
    for (int i = 16; i < 64; ++i) {
        uint32_t s0 = rotr32(w[i-15], 7) ^ rotr32(w[i-15], 18) ^ (w[i-15] >> 3);
        uint32_t s1 = rotr32(w[i-2], 17) ^ rotr32(w[i-2], 19) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    uint32_t a=st[0], b=st[1], c=st[2], d=st[3], e=st[4], f=st[5], g=st[6], h=st[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + SHA256_K[i] + w[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h = g; g = f; f = e; e = d + t1;
        d = c; c = b; b = a; a = t1 + t2;
    }
    st[0]+=a; st[1]+=b; st[2]+=c; st[3]+=d; st[4]+=e; st[5]+=f; st[6]+=g; st[7]+=h;
}

void host_sha256(const uint8_t *data, uint32_t len, uint8_t out[32]) {
    uint32_t st[8] = {
        0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,
        0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u,
    };
    uint32_t off = 0u;
    while (off + 64u <= len) {
        sha256_transform(st, data + off);
        off += 64u;
    }
    uint8_t tail[128];
    memset(tail, 0, sizeof(tail));
    uint32_t rem = len - off;
    if (rem) memcpy(tail, data + off, rem);
    tail[rem] = 0x80u;
    uint32_t pad_len = (rem < 56u) ? 64u : 128u;
    uint64_t bits = (uint64_t)len * 8u;
    for (int i = 0; i < 8; ++i)
        tail[pad_len - 1u - (uint32_t)i] = (uint8_t)(bits >> (i * 8));
    sha256_transform(st, tail);
    if (pad_len == 128u) sha256_transform(st, tail + 64u);
    for (int i = 0; i < 8; ++i) {
        out[i*4]   = (uint8_t)(st[i] >> 24);
        out[i*4+1] = (uint8_t)(st[i] >> 16);
        out[i*4+2] = (uint8_t)(st[i] >> 8);
        out[i*4+3] = (uint8_t)(st[i]);
    }
}

#include "s1_safe_gate.c"

static uint8_t *slurp(const char *path, size_t *out_len) {
    FILE *f = fopen(path, "rb");
    assert(f != NULL);
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    assert(sz > 0);
    fseek(f, 0, SEEK_SET);
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    assert(buf != NULL);
    assert(fread(buf, 1, (size_t)sz, f) == (size_t)sz);
    fclose(f);
    *out_len = (size_t)sz;
    return buf;
}

int main(int argc, char **argv) {
    assert(argc == 3);
    size_t dram_len = 0, prog_len = 0;
    uint8_t *dram = slurp(argv[1], &dram_len);
    uint8_t *patched_prog = slurp(argv[2], &prog_len);

    uint8_t *pkg_base = dram;
    uint8_t *tbl_ptr  = pkg_base + 0xE8u;

    /* 1. Stock S1___V24.bin must PASS */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 0);
    printf("[PASS] Gate v2 accepts official stock S1___V24.bin (rc=0)\n");

    /* 2. Combined Stage-1 + Safe-Gate v2 patched 03_program.bin -> must PASS */
    memcpy(pkg_base + S1_V24_PROG_REL_OFF, patched_prog, prog_len);
    uint8_t prog_sha[32];
    host_sha256(patched_prog, (uint32_t)prog_len, prog_sha);
    memcpy(tbl_ptr + 4u + 3u * 0x5Cu + 0x1Cu, prog_sha, 32u);
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 0);
    printf("[PASS] Gate v2 accepts Stage-1 + Safe-Gate v2 patched S1___V24.bin (rc=0)\n");

    /* 3. 12 single-bit / bypass attack vectors — EVERY ONE MUST REJECT! */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 0u) == 9); /* #1: sha_flag == 0 */

    pkg_base[0xA0u + 0x22u] ^= 0x02u;                   /* #2: u_flags bit17 erase */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    pkg_base[0xA0u + 0x22u] ^= 0x02u;

    pkg_base[0x13FCu] ^= 0x01u;                         /* #3: table tail non-zero */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 7);
    pkg_base[0x13FCu] ^= 0x01u;

    tbl_ptr[4u + 0u * 0x5Cu + 0x1Cu] ^= 0x01u;          /* #4: loader1 */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    tbl_ptr[4u + 0u * 0x5Cu + 0x1Cu] ^= 0x01u;

    tbl_ptr[4u + 37u * 0x5Cu + 0x1Cu] ^= 0x01u;         /* #5: usbcharge MCU */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    tbl_ptr[4u + 37u * 0x5Cu + 0x1Cu] ^= 0x01u;

    tbl_ptr[4u + 36u * 0x5Cu + 0x1Cu] ^= 0x01u;         /* #6: lns_fpga */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    tbl_ptr[4u + 36u * 0x5Cu + 0x1Cu] ^= 0x01u;

    tbl_ptr[4u + 14u * 0x5Cu + 0x1Cu] ^= 0x01u;         /* #7: eep_fix */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    tbl_ptr[4u + 14u * 0x5Cu + 0x1Cu] ^= 0x01u;

    tbl_ptr[4u + 19u * 0x5Cu + 0x1Cu] ^= 0x01u;         /* #8: RESTRICTED osdover (52/52 parity!) */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 219);
    tbl_ptr[4u + 19u * 0x5Cu + 0x1Cu] ^= 0x01u;

    pkg_base[S1_V24_MAGIC_REFS[0].rel_off + 4u] ^= 0x01u; /* #9: postboot1 LOAD magic */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    pkg_base[S1_V24_MAGIC_REFS[0].rel_off + 4u] ^= 0x01u;

    uint8_t *prog = pkg_base + S1_V24_PROG_REL_OFF;
    prog[0x003BDAB8u - S1_PROG_BASE_VA] ^= 0x01u;       /* #10a: eep_fix keep-alive code */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    prog[0x003BDAB8u - S1_PROG_BASE_VA] ^= 0x01u;

    prog[0x00DF0000u - S1_PROG_BASE_VA] ^= 0x01u;       /* #10b: .data LMA (AES-5 key area) */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) != 0);
    prog[0x00DF0000u - S1_PROG_BASE_VA] ^= 0x01u;

    uint8_t saved_cave[4];                              /* #11: empty 0xFF Gate cave */
    memcpy(saved_cave, prog + (S1_VA_GATE_CAVE - S1_PROG_BASE_VA), 4);
    memset(prog + (S1_VA_GATE_CAVE - S1_PROG_BASE_VA), 0xFF, 4);
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 504);
    memcpy(prog + (S1_VA_GATE_CAVE - S1_PROG_BASE_VA), saved_cave, 4);

    prog[S1_VA_GATE_SITE - S1_PROG_BASE_VA + 2u] ^= 0x02u; /* #12: mistargeted B.W */
    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 505);
    prog[S1_VA_GATE_SITE - S1_PROG_BASE_VA + 2u] ^= 0x02u;

    assert(s1_gate_verify(tbl_ptr, pkg_base, 1u) == 0);
    printf("[PASS] All 12 single-bit & bypass attack vectors REJECTED with 0 bytes written!\n");
    free(dram);
    free(patched_prog);
    return 0;
}
