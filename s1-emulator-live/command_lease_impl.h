/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Natural pre-instruction callback and prepare validation, under d->mutex.
 * Epochs are observed submit invocations, NOT invented allocator generations.
 * No event grants a resource, no snapshot is refreshed during consumption. */
#include "command_structure.h"
static bool s1_live_lease_read(S1GPU *d, uint32_t a, void *dst, size_t n, bool code)
{
    return s1_live_input_ram_read(current_cpu, d->high, d->low, a, dst, n, code);
}

static void s1_live_command_capture(S1GPU *d)
{
    static const uint8_t code[16] = {
        0x70,0xb5,0x0d,0x46,0x04,0x46,0xf5,0xf7,
        0xb0,0xff,0x96,0xf7,0x53,0xfa,0x41,0xf2,
    };
    S1LiveCommandLease *l = &d->live_commands;
    uint32_t regs[16]; bool thumb;
    l->valid = false;
    l->epoch++;
    if (l->epoch > 4096 || !current_cpu || current_cpu->cpu_index != 2 ||
        d->pair.fault || !s1_gpu_objects_arm_regs(current_cpu, regs, &thumb) || !thumb ||
        regs[14] != 0x3cf781 || regs[4] > UINT32_MAX - 0x70 ||
        regs[0] != regs[4] + 0x30 || regs[5] != regs[0] ||
        !s1_live_lease_read(d, 0x3d2f4e, l->code, 16, true) ||
        memcmp(code, l->code, 16)) return;
    l->packet = regs[4]; l->descriptor = regs[0];
    l->pair = d->pair.pairs + 1;
    if (!s1_live_lease_read(d, l->packet, l->header, 8, false) ||
        (uint32_t)ldl_le_p(l->header) != 1 ||
        (uint32_t)ldl_le_p(l->header + 4) != 10 ||
        !s1_live_lease_read(d, l->packet + 0x24, l->link, 8, false) ||
        !s1_live_lease_read(d, l->descriptor, l->desc, 64, false)) return;
    l->producer = (uint32_t)ldl_le_p(l->link + 4);
    if (l->producer != 0x05c67460 ||
        !s1_live_lease_read(d, l->producer, l->prod, 96, false) ||
        !s1_live_lease_read(d, 0x026e963c, l->g, 16, false)) return;
    for (unsigned i = 0; i < 2; i++) {
        const uint8_t *p = l->prod + (i ? 0x30 : 4);
        uint64_t n = UINT64_C(4) * (uint32_t)ldl_le_p(l->desc + i * 8 + 4);
        if (n > S1_LIVE_COMMAND_BYTES) return;
        l->lane[i] = (S1LiveCommandSpan){
            .base=(uint32_t)ldl_le_p(p + 4), .va=(uint32_t)ldl_le_p(p + 8),
            .cursor=(uint32_t)ldl_le_p(p + 12), .end=(uint32_t)ldl_le_p(p + 16),
            .dma=(uint32_t)ldl_le_p(l->desc + i * 8), .bytes=n,
        };
    }
    if (!s1_live_command_bounds((uint32_t)ldl_le_p(l->g + 4),
            (uint32_t)ldl_le_p(l->g + 8), (uint32_t)ldl_le_p(l->g + 12), l->lane)) return;
    for (unsigned i = 0; i < 2; i++) {
        S1LiveCommandSpan *s = l->lane + i;
        if (!s1_live_lease_read(d, s->va + s->dma - s->base,
                l->payload + (i ? l->lane[0].bytes : 0), s->bytes, false)) return;
    }
    l->valid = true;
    TRACE("command-source epoch=%" PRIu64 " pair=%" PRIu64 " packet=%08x producer=%08x "
          "pc=003d2f4e lr=003cf781 type=10 flags=1 dma=%08x,%08x bytes=%u,%u\n",
          l->epoch, d->pair.pairs + 1, l->packet, l->producer,
          l->lane[0].dma, l->lane[1].dma, l->lane[0].bytes, l->lane[1].bytes);
}

static bool s1_live_command_claim(S1GPU *d, const uint8_t prod[96])
{
    S1LiveCommandLease *l = &d->live_commands;
    uint8_t check[96];
    l->active = false;
    if (!l->valid || l->epoch <= l->consumed || l->pair != d->pair.pairs + 1 ||
        d->objects.poisoned || d->pair.fault ||
        !current_cpu || current_cpu->cpu_index != 2 ||
        !d->pair.locked || d->pair.fresh[0] != 3 || d->pair.fresh[1] != 3 ||
        d->pair.core.dmp_ready != 1 || d->pair.core.pending ||
        memcmp(prod, l->prod, 96) || memcmp(d->g_submit, l->g, 16)) return false;
    /* A claim is one-shot even if a later comparison fails. */
    l->consumed = l->epoch;
    l->valid = false;
#define S1_LIVE_SAME(a, data, n) \
    (s1_live_lease_read(d, (a), check, (n), false) && !memcmp(check, (data), (n)))
    if (!S1_LIVE_SAME(l->packet, l->header, 8) ||
        !S1_LIVE_SAME(l->packet + 0x24, l->link, 8) ||
        !S1_LIVE_SAME(l->descriptor, l->desc, 64) ||
        !S1_LIVE_SAME(l->producer, l->prod, 96)) return false;
#undef S1_LIVE_SAME
    for (unsigned i = 0; i < 2; i++) {
        S1LiveCommandSpan *s = l->lane + i;
        if (s->dma != d->dma[i] || s->bytes != d->len[i] ||
            (uint64_t)s->va + s->dma - s->base != d->pa[i] ||
            !gpu_ram(d, d->pa[i], s->bytes, true)) return false;
        g_autofree uint8_t *now = g_malloc(s->bytes);
        if (!gpu_read_ram(d->pa[i], now, s->bytes) ||
            memcmp(now, l->payload + (i ? l->lane[0].bytes : 0), s->bytes)) return false;
    }
    /* Structural producer fields not explained by the source relation remain
     * fixed. All cursor duplicates must agree; no arbitrary digest whitelist. */
    if ((uint32_t)ldl_le_p(prod) != 0 || (uint32_t)ldl_le_p(prod + 4) != 0x20000 ||
        (uint32_t)ldl_le_p(prod + 44) != 0x100 ||
        (uint32_t)ldl_le_p(prod + 48) != 0x10000 ||
        (uint32_t)ldl_le_p(prod + 88) || (uint32_t)ldl_le_p(prod + 92)) return false;
    for (unsigned i = 0; i < 2; i++) {
        const uint8_t *p = prod + (i ? 0x30 : 4);
        uint32_t end = l->lane[i].end, cursor = l->lane[i].cursor;
        uint32_t last = (uint32_t)ldl_le_p(p + 28);
        if ((uint32_t)ldl_le_p(p + 20) != end || (uint32_t)ldl_le_p(p + 24) != end ||
            last < cursor || last >= end || (uint32_t)ldl_le_p(p + 32) != 0x4000 ||
            (uint32_t)ldl_le_p(p + 36) != 0x4000) return false;
    }
    if (!s1_live_command_bounds((uint32_t)ldl_le_p(l->g + 4),
            (uint32_t)ldl_le_p(l->g + 8), (uint32_t)ldl_le_p(l->g + 12), l->lane) ||
        !s1_live_lease_read(d, 0x3d2f4e, check, 16, true) ||
        memcmp(check, l->code, 16) ||
        !s1_live_command_structure(l->payload, l->lane[0].bytes,
            l->payload + l->lane[0].bytes, l->lane[1].bytes)) return false;
    l->active = true;
    TRACE("command-claim epoch=%" PRIu64 " pair=%" PRIu64 " source_stable=1 "
          "payload_stable=1 producer_stable=1 consumption=single_submit\n",
          l->epoch, d->pair.pairs + 1);
    return true;
}
