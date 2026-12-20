/* Minimal verifiable Stage-2 payload (A:\S1_DK.BIN) loaded at 0x00E00000.
 *
 * Proves end-to-end card boot from CFexpress/NVMe A:\S1_DK.BIN on DC-S1 V2.40:
 *   - Validates S1BootstrapEnv contract
 *   - Writes S1_STAGE2_PROOF_MAGIC ("OKS1") & counter into S1BootstrapEnv
 *   - When compiled with -DTEST_FAIL_BOOT=1, returns -1 without clearing
 *     S1BootGuard->consecutive_fail to verify the 2-strike auto-fuse!
 */
#include <stdint.h>
#include "s1_stage1_abi.h"

__attribute__((section(".text.s1_stage2_entry")))
int s1_stage2_entry(volatile S1BootstrapEnv *env) {
    if (!env || env->magic != S1_DK_ENV_MAGIC || env->abi_major != S1_DK_ABI_MAJOR)
        return -1;

    env->stage2_runs++;
#ifdef TEST_FAIL_BOOT
    env->stage2_proof_magic = 0x4C494146u; /* "FAIL" */
    if (env->dcache_clean)
        env->dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
    return -1;
#else
    env->stage2_proof_magic = S1_STAGE2_PROOF_MAGIC; /* "OKS1" */
    if (env->dcache_clean)
        env->dcache_clean(S1_BOOT_ENV_VA, (uint32_t)sizeof(S1BootstrapEnv));
    return 0;
#endif
}
