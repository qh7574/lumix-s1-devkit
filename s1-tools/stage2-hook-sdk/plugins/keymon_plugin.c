/* KEYMON.S1P (Slot 0 @ 0x00E50000): SMP-Atomic Physical Key Monitor Card Plugin.
 *
 * Hooks TWO verified 4-byte aligned (%4 == 0) uiTSK callsites (single atomic
 * 32-bit STR on Cortex-A7, zero torn halfword risk on 4-core SMP):
 *   1. BL Hook -> 0x00403D74 (BL 0x00400E8A, r0 = key_pkt)
 *   2. BL Hook -> 0x0040450C (BL 0x00400F02, r0 = key_pkt)
 */
#include <stdint.h>
#include "../s1_sdk_abi.h"

typedef uint32_t (*ui_key_fn)(void *key_pkt);

static const S1SdkApi *g_api = 0;
static ui_key_fn       g_next_aux = 0;
static ui_key_fn       g_next_post = 0;
static S1HookId        g_aux_id = S1_HOOK_INVALID_ID;
static S1HookId        g_post_id = S1_HOOK_INVALID_ID;

static uint32_t keymon_on_aux(void *key_pkt) {
    if (g_api && g_api->core_state) {
        volatile S1CoreState *cs = g_api->core_state;
        cs->keymon_disp_calls++;

        const volatile uint32_t *pkt = (const volatile uint32_t *)key_pkt;
        if (pkt) {
            uint32_t w0 = pkt[1];
            uint32_t w1 = pkt[5];
            if (w0 != 0u || w1 != 0u) {
                uint32_t seq = ++cs->key_press_count;
                uint32_t idx = cs->key_ring_head % S1_KEY_RING_SIZE;
                cs->key_ring_head++;
                cs->key_ring[idx].seq        = seq;
                cs->key_ring[idx].tick       = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_TICK_VA;
                cs->key_ring[idx].word0_edge = w0;
                cs->key_ring[idx].word1_edge = w1;
                cs->key_ring[idx].route      = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_ROUTE_VA;
                cs->key_ring[idx].selector   = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_SELECTOR_VA;
                cs->key_ring[idx].modal      = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_MODAL_VA;
            }
        }
    }
    return g_next_aux(key_pkt);
}

static uint32_t keymon_on_post(void *key_pkt) {
    if (g_api && g_api->core_state)
        g_api->core_state->keymon_post_calls++;
    return g_next_post(key_pkt);
}

__attribute__((section(".text.plugin_init")))
int plugin_init(const S1SdkApi *api) {
    if (!api || api->abi_major != S1_SDK_ABI_MAJOR)
        return -1;
    g_api = api;

    if (api->hook_bl(S1_SITE_UI_KEY_AUX_A, (void *)keymon_on_aux,
                     &g_aux_id, (void **)&g_next_aux) != S1_HOOK_OK)
        return -2;

    if (api->hook_bl(S1_SITE_UI_KEY_POST_B, (void *)keymon_on_post,
                     &g_post_id, (void **)&g_next_post) != S1_HOOK_OK)
        return -3;

    api->log_str("KEYMON_OK");
    return 0;
}
