/* DC-S1 V2.40 Clean-Slate ARMv7 Thumb-2 Chained Dynamic Hook Engine.
 *
 * Tail-appended chaining invariant (aligned with LIST.TXT plugin load order):
 *   If Plugin A hooks target T first, then Plugin B hooks target T second:
 *     Call T -> Plugin A --(*next_a)--> Plugin B --(*next_b)--> Stock T
 *
 * Guarantees:
 *   - 4-byte (or 6-byte) Thumb-2 B.W / BL patching + 32B trampoline pool @ 0x00E42000
 *   - PC-relative / branch / IT prologue safety classifier
 *   - Hardware Redline Firewall (protects Stage-1 loader, BootGuard, vectors)
 *   - O(1) removal of head/middle/tail node; exact byte restore when chain empties
 *   - Per-plugin owner tracking for clean bulk hot-unload
 */
#ifndef S1_HOOK_H
#define S1_HOOK_H

#include <stdint.h>
#include "s1_sdk_abi.h"

void     s1_hook_init(volatile S1BootstrapEnv *env);
int      s1_hook_bl(uint32_t callsite_addr, void *replacement, S1HookId *out_id, void **next_fn_slot);
int      s1_hook_inline(uint32_t func_addr, void *replacement, S1HookId *out_id, void **next_fn_slot);
int      s1_hook_remove(S1HookId id);
void     s1_hook_remove_all(void);
void     s1_hook_set_loading_owner(int32_t owner_slot);
uint32_t s1_hook_remove_owner(int32_t owner_slot);
uint32_t s1_hook_active_count(void);
uint32_t s1_hook_site_count(void);

#endif /* S1_HOOK_H */
