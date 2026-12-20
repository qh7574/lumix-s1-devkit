/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * Frozen S1 instruction observer for the GPU object lifecycle adapter.
 *
 * This plugin supplies only an event number. The device reads the current
 * CPU's registers and validates program identity, object headers, allocation
 * bounds and mappings itself. No object address or permission is supplied by
 * plugin arguments, QOM, or the host probe.
 *
 * Instruction execution callbacks run BEFORE the selected instruction.
 * Constructor events therefore do not, by themselves, prove initialization
 * has completed. Admission and generation transitions belong to the device.
 */

#include <string.h>

#include <qemu/qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

/* Export this one symbol from the paired QEMU executable's dynamic list. */
QEMU_PLUGIN_API void s1_gpu_natural_event(unsigned int event);

enum S1GPUEvent {
    S1_GPU_EVENT_W_CTOR = 1,
    S1_GPU_EVENT_D_CTOR = 2,
    S1_GPU_EVENT_D_RELEASE = 3,
    S1_GPU_EVENT_D_DERIVED = 4,
    S1_GPU_EVENT_D_IMPORT = 5,
    S1_GPU_EVENT_D_IMPORT_2D = 6,
    S1_GPU_EVENT_D_REBIND_EXIT = 7,
    S1_GPU_EVENT_D_REBIND_ENTRY = 8,
};

static void instruction_event(unsigned int vcpu_index, void *userdata)
{
    /* The callback executes in the current vCPU context on every CPU. */
    (void)vcpu_index;
    s1_gpu_natural_event((unsigned int)(uintptr_t)userdata);
}

static void translate_block(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    size_t count = qemu_plugin_tb_n_insns(tb);

    (void)id;
    for (size_t i = 0; i < count; i++) {
        struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
        uint64_t pc = qemu_plugin_insn_vaddr(insn);
        unsigned int event;

        switch (pc) {
        case UINT64_C(0x003bef20):
            event = S1_GPU_EVENT_W_CTOR;
            break;
        case UINT64_C(0x003d4f2c):
            event = S1_GPU_EVENT_D_CTOR;
            break;
        case UINT64_C(0x003d5288):
            event = S1_GPU_EVENT_D_RELEASE;
            break;
        case UINT64_C(0x003d4f9e):
            event = S1_GPU_EVENT_D_DERIVED;
            break;
        case UINT64_C(0x003d50b6):
            event = S1_GPU_EVENT_D_IMPORT;
            break;
        case UINT64_C(0x003d5166):
            event = S1_GPU_EVENT_D_IMPORT_2D;
            break;
        case UINT64_C(0x003d5284):
            event = S1_GPU_EVENT_D_REBIND_EXIT;
            break;
        case UINT64_C(0x003d517e):
            event = S1_GPU_EVENT_D_REBIND_ENTRY;
            break;
        default:
            continue;
        }

        qemu_plugin_register_vcpu_insn_exec_cb(
            insn, instruction_event, QEMU_PLUGIN_CB_R_REGS,
            (void *)(uintptr_t)event);
    }
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
                                         const qemu_info_t *info,
                                         int argc, char **argv)
{
    (void)argv;
    if (!info || !info->system_emulation || !info->target_name ||
        strcmp(info->target_name, "arm") || argc != 0 ||
        QEMU_PLUGIN_VERSION < info->version.min ||
        QEMU_PLUGIN_VERSION > info->version.cur) {
        return -1;
    }

    qemu_plugin_register_vcpu_tb_trans_cb(id, translate_block);
    return 0;
}
