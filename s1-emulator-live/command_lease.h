/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef S1_LIVE_COMMAND_LEASE_H
#define S1_LIVE_COMMAND_LEASE_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#define S1_LIVE_COMMAND_BYTES 131072u

typedef struct S1LiveCommandSpan {
    uint32_t base, va, cursor, end, dma, bytes;
} S1LiveCommandSpan;

/* Pure bounds predicate; neither reads RAM nor authorizes a draw. All sums
 * are widened before arithmetic, including VA values with bit31 set. */
static bool s1_live_command_bounds(uint32_t low, uint32_t high, uint32_t size,
                                   const S1LiveCommandSpan lane[2])
{
    if (low != 0x08cbe800 || high != 0x88cbe800 || size != 0x01700000 ||
        (uint64_t)lane[0].bytes + lane[1].bytes > S1_LIVE_COMMAND_BYTES) return false;
    for (unsigned i = 0; i < 2; i++) {
        const S1LiveCommandSpan *s = lane + i;
        if (s->base != (i ? 0x09be4800u : 0x09b64800u) ||
            !s->bytes || (s->bytes & 7) || (s->dma & 7) ||
            s->dma < s->base || (uint64_t)s->dma + s->bytes > (uint64_t)low + size ||
            (uint64_t)high + s->base - low != s->va ||
            (uint64_t)s->base + (uint64_t)s->cursor * 4 != s->dma ||
            (uint64_t)s->base + (uint64_t)s->end * 4 != (uint64_t)s->dma + s->bytes)
            return false;
    }
    return !((uint64_t)lane[0].dma < (uint64_t)lane[1].dma + lane[1].bytes &&
             (uint64_t)lane[1].dma < (uint64_t)lane[0].dma + lane[0].bytes);
}

typedef struct S1LiveCommandLease {
    bool valid, active;
    uint64_t epoch, consumed, pair;
    uint32_t packet, descriptor, producer;
    uint8_t code[16], header[8], link[8], desc[64], prod[96], g[16];
    S1LiveCommandSpan lane[2];
    uint8_t payload[S1_LIVE_COMMAND_BYTES];
} S1LiveCommandLease;
#endif
