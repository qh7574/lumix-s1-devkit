/* Host unit tests for DC-S1 V2.40 Hardened Dynamic Hook Engine v2 (s1_hook.c). */
#define S1_HOST_TEST 1
#include <assert.h>
#include <stdio.h>
#include "s1_hook.c"

typedef int (*mock_fn_t)(int x);
static mock_fn_t g_next_a = 0;
static mock_fn_t g_next_b = 0;
static mock_fn_t g_next_c = 0;
static int g_order[8];
static int g_order_n = 0;

static int stock_fn(int x) { g_order[g_order_n++] = 99; return x + 1; }
static int mod_a(int x)    { g_order[g_order_n++] = 1;  return g_next_a(x * 2); }
static int mod_b(int x)    { g_order[g_order_n++] = 2;  return g_next_b(x + 10); }
static int mod_c(int x)    { g_order[g_order_n++] = 3;  return g_next_c(x + 100); }

int main(void) {
    /* 1. Thumb-2 BL & B.W encode/decode round-trip */
    uint16_t h1 = 0, h2 = 0;
    assert(encode_thumb_branch24(S1_SITE_UI_KEY_AUX_A, 0x00E50001u, 0xD000u, &h1, &h2) == S1_HOOK_OK);
    assert(is_thumb_bl(h1, h2));
    assert(decode_thumb_bl(S1_SITE_UI_KEY_AUX_A, h1, h2) == 0x00E50001u);
    assert(encode_thumb_branch24(0x00400000u, 0x02000001u, 0xD000u, &h1, &h2) == S1_HOOK_ERR_RANGE);

    /* 2. PC-relative prologue safety classifier */
    assert(is_thumb32_first_hw(0xE92Du) == 1);
    assert(is_thumb32_first_hw(0x2015u) == 0);
    assert(thumb32_is_reloc_safe(0xE92Du, 0x41F0u) == 1);
    assert(thumb32_is_reloc_safe(0xF000u, 0xF800u) == 0);

    /* 3. Strict 4-byte SMP alignment enforcement (%4 == 2 MUST be rejected!) */
    s1_hook_init(0);
    S1HookId id = -1;
    void *slot = (void *)stock_fn;
    assert(s1_hook_inline(0x00400F52u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_UNALIGNED);
    assert(s1_hook_bl(0x00403D6Eu, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_UNALIGNED);

    /* 4. Comprehensive Hardware Redline Firewall */
    assert(s1_hook_inline(0x00130004u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED); /* vectors */
    assert(s1_hook_inline(0x00165800u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED); /* live EEPROM */
    assert(s1_hook_bl(0x0021D2F4u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);     /* menu updater */
    assert(s1_hook_bl(0x0022795Cu, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);     /* Channel-4 */
    assert(s1_hook_bl(0x003BD078u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);     /* body updater */
    assert(s1_hook_bl(S1_SITE_UI_KEY_DISP_A, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);
    assert(s1_hook_bl(0x005918E4u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);     /* Safe-Gate */
    assert(s1_hook_bl(0x00614DCCu, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED);     /* SHA-256 */
    assert(s1_hook_inline(0x006D2CD0u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED); /* RTOS IRQ */
    assert(s1_hook_inline(0x00DB5100u, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_PROTECTED); /* .data LMA */

    /* 5. Multi-plugin tail-appended chaining on verified %4==0 site (0x00403D74) */
    g_next_a = stock_fn;
    S1HookId id_a = -1, id_b = -1, id_c = -1;
    s1_hook_set_loading_owner(0);
    assert(s1_hook_bl(S1_SITE_UI_KEY_AUX_A, (void *)mod_a, &id_a, (void **)&g_next_a) == S1_HOOK_OK);
    s1_hook_set_loading_owner(1);
    assert(s1_hook_bl(S1_SITE_UI_KEY_AUX_A, (void *)mod_b, &id_b, (void **)&g_next_b) == S1_HOOK_OK);
    s1_hook_set_loading_owner(2);
    assert(s1_hook_bl(S1_SITE_UI_KEY_AUX_A, (void *)mod_c, &id_c, (void **)&g_next_c) == S1_HOOK_OK);
    assert(s1_hook_site_count() == 1u && s1_hook_active_count() == 3u);
    assert(s1_hook_inline(S1_SITE_UI_KEY_AUX_A, (void *)mod_a, &id, &slot) == S1_HOOK_ERR_CONFLICT);

    g_order_n = 0;
    assert(mod_a(5) == 121 && g_order_n == 4);
    assert(g_order[0] == 1 && g_order[1] == 2 && g_order[2] == 3 && g_order[3] == 99);

    /* 6. Remove middle node & owner bulk unload */
    assert(s1_hook_remove(id_b) == S1_HOOK_OK);
    g_order_n = 0;
    assert(mod_a(5) == 111 && g_order_n == 3);
    assert(s1_hook_remove_owner(2) == 1u);
    assert(s1_hook_remove_owner(0) == 1u);
    assert(s1_hook_active_count() == 0u && s1_hook_site_count() == 0u);

    /* 7. Monotonic trampoline allocation (never recycles freed slot -> zero SMP UAF) */
    void *s_inline = (void *)stock_fn;
    assert(s1_hook_inline(0x00403000u, (void *)mod_a, &id_a, &s_inline) == S1_HOOK_OK);
    assert(s_tramp_next == 1u);
    assert(s1_hook_remove(id_a) == S1_HOOK_OK);
    assert(s1_hook_inline(0x00403000u, (void *)mod_a, &id_a, &s_inline) == S1_HOOK_OK);
    assert(s_tramp_next == 2u); /* monotonic! */

    printf("[PASS] s1_hook v2 host unit tests (4B SMP alignment, expanded redlines, 3-way chaining, monotonic tramps)\n");
    return 0;
}
