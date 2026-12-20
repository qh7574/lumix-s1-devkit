/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Include after gpu_object/gpu_overlap. Diagnostic only, never grants access. */
static void s1_live_pair20_payload(S1GPU *d, const uint8_t prod[96])
{
    static bool captured;
    uint8_t again[96];
    uint32_t regs[16];
    bool thumb = false;
    if (captured || !current_cpu || current_cpu->cpu_index != 2 ||
        d->pair.pairs != 19 || d->pair.fault || !d->pair.locked ||
        d->pair.fresh[0] != 3 || d->pair.fresh[1] != 3 ||
        d->pair.core.dmp_ready != 1 ||
        d->g_high != (uint64_t)d->g_low + UINT64_C(0x80000000) ||
        !d->len[0] || !d->len[1] ||
        (uint64_t)d->len[0] + d->len[1] > 131072) {
        TRACE("payload-witness pair=20 denied=context_or_budget\n");
        return;
    }
    /* Every span is validated before the first payload read. The checks
     * authorize this bounded observation only; they do not accept commands. */
    for (unsigned i = 0; i < 2; i++) {
        const uint8_t *lane = prod + (i ? 0x30 : 4);
        uint64_t base = (uint32_t)ldl_le_p(lane + 4);
        uint64_t va = (uint32_t)ldl_le_p(lane + 8);
        uint64_t a = d->dma[i], n = d->len[i];
        if ((a & 7) || (n & 7) || base < d->g_low || a < base ||
            a + n > (uint64_t)d->g_low + d->g_length ||
            base + UINT64_C(4) * ldl_le_p(lane + 12) != a ||
            base + UINT64_C(4) * ldl_le_p(lane + 16) != a + n ||
            va != (uint64_t)d->g_high + base - d->g_low ||
            d->pa[i] != va + a - base ||
            !gpu_ram(d, a, n, false) || !gpu_ram(d, d->pa[i], n, true)) {
            TRACE("payload-witness pair=20 denied=lane_mapping lane=%u "
                  "base=%08" PRIx64 " va=%08" PRIx64 " dma=%08" PRIx64 " n=%" PRIu64
                  " low=%08x high=%08x window=%08x pa=%08x cursor=%08x end=%08x "
                  "lowmap=%u highmap=%u\n", i, base, va, a, n,
                  d->g_low, d->g_high, d->g_length, d->pa[i],
                  ldl_le_p(lane + 12), ldl_le_p(lane + 16),
                  gpu_ram(d, a, n, false), gpu_ram(d, d->pa[i], n, true));
            return;
        }
        for (unsigned j = 0; j < 2; j++) {
            if (gpu_overlap(a, n, d->main_slots[j], FRAME) ||
                gpu_overlap(a, n, gpu_tiles[j], TILE_BYTES)) {
                TRACE("payload-witness pair=20 denied=surface_overlap\n");
                return;
            }
        }
        if (gpu_overlap(a, n, d->texture_dma, 3 * 3584)) return;
        for (unsigned j = 0; j < d->anchor_count; j++) {
            if (gpu_overlap(a, n, d->anchors[j] & 0x7fffffffu,
                            d->anchor_bytes[j])) return;
        }
    }
    if (gpu_overlap(d->dma[0], d->len[0], d->dma[1], d->len[1]) ||
        !gpu_object(d, 0x05c67460, again, sizeof again) ||
        memcmp(prod, again, sizeof again)) {
        TRACE("payload-witness pair=20 denied=overlap_or_changed_producer\n");
        return;
    }
    captured = true;
    bool have_regs = s1_gpu_objects_arm_regs(current_cpu, regs, &thumb);
    TRACE("payload-context pair=20 submit=%" PRIu64 " events=%u next_object_generation=%" PRIu64
          " producer_generation=unobserved cpu=%d regs_valid=%u thumb=%u pc=%08x lr=%08x "
          "locked=%u fresh=%u,%u ready=%u budget=131072 acceptance=unchanged\n",
          d->objects.submit_count, d->objects.event_count, d->objects.next_generation,
          current_cpu->cpu_index, have_regs, thumb, have_regs ? regs[15] : 0,
          have_regs ? regs[14] : 0, d->pair.locked, d->pair.fresh[0],
          d->pair.fresh[1], d->pair.core.dmp_ready);
    for (unsigned i = 0; i < 2; i++) {
        size_t n = d->len[i];
        g_autofree uint8_t *data = g_malloc(n);
        g_autofree uint8_t *second = g_malloc(n);
        if (!gpu_read_ram(d->pa[i], data, n) ||
            !gpu_ram(d, d->pa[i], n, true) ||
            !gpu_read_ram(d->pa[i], second, n)) {
            TRACE("payload-witness pair=20 lane=%u denied=read\n", i);
            return;
        }
        g_autofree char *sha = g_compute_checksum_for_data(G_CHECKSUM_SHA256, data, n);
        bool stable = !memcmp(data, second, n) &&
            gpu_object(d, 0x05c67460, again, sizeof again) &&
            !memcmp(prod, again, sizeof again);
        TRACE("payload-witness pair=20 lane=%u dma=%08x pa=%08x bytes=%zu sha=%s "
              "stable=%u role=observation_only\n", i, d->dma[i], d->pa[i], n, sha, stable);
        static const char digits[] = "0123456789abcdef";
        char hex[513];
        for (size_t offset = 0; offset < n; offset += 256) {
            size_t count = MIN(n - offset, 256);
            for (size_t j = 0; j < count; j++) {
                hex[j * 2] = digits[data[offset + j] >> 4];
                hex[j * 2 + 1] = digits[data[offset + j] & 15];
            }
            hex[count * 2] = 0;
            TRACE("payload-chunk pair=20 lane=%u offset=%zu bytes=%zu hex=%s\n",
                  i, offset, count, hex);
        }
    }
}
