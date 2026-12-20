/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Include in a single translation unit. Use only the model's decoder and
 * rasterizer on submission. Its public write routine would signal early. */
#ifndef S1_DMP_PAIR_H
#define S1_DMP_PAIR_H
#define MC892_STANDALONE
#include "./mc892_osd_gpu.c"

typedef struct {
    MC892OSD core;
    bool fault;
    bool initial_clear;
    bool locked;
    bool drain_armed;
    uint8_t fresh[2];
    uint8_t acked;
    uint64_t pairs;
    bool (*publish)(MC892OSD *core);
    bool (*complete_empty)(MC892OSD *core, uint64_t jobs);
    /* Optional observer: no acceptance decision or guest-memory access. */
    void (*diagnostic)(const MC892OSD *core, const char *gate, unsigned reason,
                       uint64_t jobs, const MC892DMPStats *before);
} S1Pair;

static void s1_pair_diag(S1Pair *device, const char *gate, unsigned reason,
                         uint64_t jobs, const MC892DMPStats *before)
{
    if (device->diagnostic) {
        device->diagnostic(&device->core, gate, reason, jobs, before);
    }
}

static bool s1_pair_write(S1Pair *device, uint32_t off, unsigned size, uint32_t value)
{
    MC892OSD *s = &device->core;
    uint32_t base = off & ~3u;
    if (device->fault || off >= MC892_DMP_SIZE) {
        return false;
    }
    bool idle = !device->locked && !device->drain_armed && !s->pending &&
                !s->active_irq && !s->dmp_ready && !device->fresh[0] && !device->fresh[1];
    bool done = (s->regs[0x58 / 4] & DONE_BIT) != 0;
    if (base == 0x1020 || base == 0x1800) {
        unsigned bit = base == 0x1020 ? 1 : 2;
        /* CPU2 clears this register once at startup, before either list. */
        if (off == 0x1800 && size == 4 && !value && idle && !done &&
            !device->pairs && !device->initial_clear) {
            device->initial_clear = true;
            return mc892_osd_write(s, MC892_DMP_BASE + off, size, value);
        }
        if (size != 4 || (off & 3) || value || !(s->pending & bit)) {
            device->fault = true;
            return false;
        }
        if (!mc892_osd_write(s, MC892_DMP_BASE + off, size, value)) {
            device->fault = true;
            return false;
        }
        device->acked |= bit;
        if (device->acked == 3 && !s->pending) {
            device->locked = false;
            device->fresh[0] = device->fresh[1] = 0;
        }
        return true;
    }
    if (base == 0x1214) {
        /* CPU2 in 028 reconfigures with bit 24 clear after draining. */
        bool configure = !done && (value == 0x0100ffff ||
                                   (device->pairs && !device->acked && value == 0x0000ffff));
        bool drain = value == 0x01000000 && done && device->acked == 3;
        if (size != 4 || (off & 3) || !idle || !(configure || drain)) {
            device->fault = true;
            return false;
        }
        device->drain_armed = drain;
        return mc892_osd_write(s, MC892_DMP_BASE + off, size, value);
    }
    if (base == 0x10d4 || base == 0x10dc || base == 0x10e4 || base == 0x10ec) {
        unsigned lane = base == 0x10e4 || base == 0x10ec;
        if (done || device->drain_armed || (device->locked && lane == 0) ||
            size != 4 || (off & 3) || !value) {
            device->fault = true;
            return false;
        }
        if (!mc892_osd_write(s, MC892_DMP_BASE + off, size, value)) {
            device->fault = true;
            return false;
        }
        device->fresh[lane] |= (base == 0x10d4 || base == 0x10e4) ? 1 : 2;
        return true;
    }
    if (base == 0x10d0 || base == 0x10e0) {
        unsigned lane = base == 0x10e0;
        if (size != 4 || (off & 3) || !value || device->fresh[lane] != 3 ||
            (lane ? !device->locked : device->locked) || s->pending || s->active_irq ||
            (s->regs[0x58 / 4] & DONE_BIT) || device->drain_armed) {
            device->fault = true;
            s1_pair_diag(device, "pair_guard", 1, 0, NULL);
            return false;
        }
        s1_pair_diag(device, "pair_guard", 0, 0, NULL);
        if (!lane) {
            device->locked = true;
            device->acked = 0;
        }
    }
    if (base != 0x10d0 && base != 0x10e0 && base != 0x001c && base != 0x20f0) {
        return mc892_osd_write(s, MC892_DMP_BASE + off, size, value);
    }
    uint32_t *word = osd_word(s, MC892_DMP_BASE + off, size);
    if (!word) {
        device->fault = true;
        s1_pair_diag(device, "pair_word", 1, 0, NULL);
        return false;
    }
    unsigned shift = (off & 3) * 8;
    uint32_t mask = (UINT32_MAX >> ((4 - size) * 8)) << shift;
    *word = (*word & ~mask) | ((value << shift) & mask);
    s->dmp_write_count++;
    if (!*word) {
        return true;
    }
    unsigned lane = base == 0x10e0;
    if ((base != 0x10d0 && !lane) || *word != (lane ? 1u : 0x10001u) ||
        s->pending || s->dmp_ready != lane) {
        device->fault = true;
        s1_pair_diag(device, "pair_submit", 1, 0, NULL);
        return false;
    }
    *word = 0;
    MC892DMPStats before = s->dmp_stats;
    dmp_submit(s, lane);
    if (lane == 0 && s->dmp_ready == 1) {
        s1_pair_diag(device, "lane_ready", 0, 0, &before);
        return true;
    }
    MC892DMPStats after = s->dmp_stats;
    uint64_t jobs = after.completed_jobs - before.completed_jobs;
    /* First failed term only; preserve the original short-circuit order. */
    unsigned reason = !lane ? 1 : s->dmp_ready ? 2 : !jobs ? 3 :
        after.rendered_jobs - before.rendered_jobs != jobs ? 4 :
        after.rejected_batches ? 5 : after.failed_jobs ? 6 :
        after.skipped_primitives ? 7 : 0;
    s1_pair_diag(device, "core_stats", reason, jobs, &before);
    if (reason) {
        device->fault = true;
        return false;
    }
    uint64_t empty_jobs = after.empty_band_jobs - before.empty_band_jobs;
    if (empty_jobs) {
        uint64_t pixels = after.pixels_written - before.pixels_written;
        if (empty_jobs > jobs) {
            s1_pair_diag(device, "empty_route", 1, jobs, &before);
            device->fault = true;
            return false;
        }
        bool all_empty = empty_jobs == jobs;
        if (all_empty) {
            /* empty_route: 1=invalid count, 2=pixels changed, 3=callback
             * absent, 4=callback returned false, 0=callback returned true. */
            reason = after.pixels_written != before.pixels_written ? 2 :
                !device->complete_empty ? 3 :
                !device->complete_empty(s, jobs) ? 4 : 0;
            s1_pair_diag(device, "empty_route", reason, jobs, &before);
            if (reason) {
                device->fault = true;
                return false;
            }
        } else {
            /* A mixed batch is a normal publication once every job completed
             * and at least one validated non-empty job wrote pixels.  An
             * empty job is already witnessed by the renderer's range and
             * geometry checks; zero aggregate writes have no such witness. */
            reason = !pixels ? 2 : 0;
            s1_pair_diag(device, "empty_route", reason, jobs, &before);
            if (reason) {
                device->fault = true;
                return false;
            }
            bool rejected = device->publish && !device->publish(s);
            s1_pair_diag(device, "publish", rejected ? 1 : 0, jobs, &before);
            if (rejected) {
                device->fault = true;
                return false;
            }
        }
    } else {
        bool rejected = device->publish && !device->publish(s);
        s1_pair_diag(device, "publish", rejected ? 1 : 0, jobs, &before);
        if (rejected) {
            device->fault = true;
            return false;
        }
    }
    device->pairs++;
    s->dmp_submissions[0]++;
    s->dmp_submissions[1]++;
    s->pending |= 3;
    s->regs[0x58 / 4] |= DONE_BIT;
    s->drain = false;
    dispatch(s);
    return true;
}

static bool s1_pair_read(S1Pair *device, uint32_t off, unsigned size, uint32_t *value)
{
    if (device->fault || off >= MC892_DMP_SIZE) {
        return false;
    }
    /* The core clears DONE even on byte reads of the drain register. */
    if ((off & ~3u) == 0x1200 && (size != 4 || (off & 3))) {
        device->fault = true;
        return false;
    }
    if (!mc892_osd_read(&device->core, MC892_DMP_BASE + off, size, value)) {
        return false;
    }
    if (off == 0x1200 && device->drain_armed) {
        device->drain_armed = false;
        device->acked = 0;
    }
    return true;
}
#endif
