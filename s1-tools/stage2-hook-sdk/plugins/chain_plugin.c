/* CHAIN.S1P (Slot 1 @ 0x00E60000): Chained SMP-Atomic Hook & UI State Tracker Plugin.
 *
 * Appends a SECOND hook onto the verified 4-byte aligned (%4 == 0) callsite
 * 0x00403D74 already hooked by KEYMON.S1P, proving tail-appended multi-plugin
 * chaining with single-copy 32-bit atomic patching:
 *   Stock 0x00403D74 -> KEYMON.S1P -> CHAIN.S1P -> Stock 0x00400E8A
 */
#include <stdint.h>
#include "../s1_sdk_abi.h"

typedef uint32_t (*ui_key_fn)(void *key_pkt);

static const S1SdkApi *g_api = 0;
static ui_key_fn       g_next_aux = 0;
static S1HookId        g_aux_id = S1_HOOK_INVALID_ID;

static uint32_t chain_on_aux(void *key_pkt) {
    if (g_api && g_api->core_state) {
        volatile S1CoreState *cs = g_api->core_state;
        cs->chain_disp_calls++;
        cs->last_tick     = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_TICK_VA;
        cs->last_route    = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_ROUTE_VA;
        cs->last_selector = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_SELECTOR_VA;
        cs->last_modal    = *(const volatile uint32_t *)(uintptr_t)S1_RAM_UI_MODAL_VA;
    }
    return g_next_aux(key_pkt);
}

__attribute__((section(".text.plugin_init")))
int plugin_init(const S1SdkApi *api) {
    if (!api || api->abi_major != S1_SDK_ABI_MAJOR)
        return -1;
    g_api = api;

    if (api->hook_bl(S1_SITE_UI_KEY_AUX_A, (void *)chain_on_aux,
                     &g_aux_id, (void **)&g_next_aux) != S1_HOOK_OK)
        return -2;

    api->log_str("CHAIN_OK");
    return 0;
}
