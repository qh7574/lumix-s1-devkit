/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef S1_GPU_OBJECTS_H
#define S1_GPU_OBJECTS_H

/*
 * GPU022 natural-lifecycle METADATA ONLY, based on frozen GPU021.
 * Include before typedef S1GPU. The bridge owns one QemuMutex and holds it
 * around every call, including submit refresh and inspection of these fields.
 * Zero-initialize once at device creation. There is intentionally no unlatch,
 * permission, QOM, GPU completion, IRQ, MMIO or guest-write interface here.
 *
 * The bridge may supply only the enum from its fixed per-instruction plugin;
 * pointers always come from current_cpu's ARM registers. regs[15] is diagnostic
 * (TCG may expose the TB PC), never a substitute for the plugin binding. The
 * caller must not expose this interface as a host-controlled event injector.
 *
 * Code bytes below were extracted read-only at VA - 0x130000 from 03_program.bin
 * SHA256 1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06.
 * Local 16-byte comparisons establish the bound instruction identity, not a
 * full-program hash. The boot/input path must separately retain that file pin.
 */
#include "exec/address-spaces.h"
#include "exec/gdbstub.h"
#include "exec/memory.h"
#include "hw/core/cpu.h"

#define S1_GPU_OBJECT_EVENT_CAP 4096u
/* Each event can introduce at most one lifetime address. Event processing
 * refuses new records on the final event slot, so this is the strict maximum. */
#define S1_GPU_OBJECT_CAP (S1_GPU_OBJECT_EVENT_CAP - 1u)
#define S1_GPU_OBJECT_BYTE_CAP (3u * 1024u * 1024u) /* finite 128-tick observation budget */
#define S1_GPU_OBJECT_W_BYTES 0x38u
#define S1_GPU_OBJECT_D_BYTES 0x28u

typedef enum S1GPUObjectEvent {
    S1_GPU_OBJECT_W_CTOR = 1,        /* 3bef20: r4 */
    S1_GPU_OBJECT_D_CTOR = 2,        /* 3d4f2c: r4; input r5, not dereferenced */
    S1_GPU_OBJECT_D_RELEASE = 3,     /* 3d5288: r0, before function executes */
    S1_GPU_OBJECT_D_DERIVED = 4,     /* 3d4f9e: r4, source r5, offset r6 */
    S1_GPU_OBJECT_D_IMPORT = 5,      /* 3d50b6: r4 */
    S1_GPU_OBJECT_D_IMPORT_2D = 6,   /* 3d5166: r4 */
    S1_GPU_OBJECT_D_REBIND_EXIT = 7, /* 3d5284: r4, r7 == 0 for success */
    S1_GPU_OBJECT_D_REBIND_ENTRY = 8 /* 3d517e: r0, before prologue */
} S1GPUObjectEvent;

typedef enum S1GPUObjectReason {
    S1_GPU_OBJECT_OK,
    S1_GPU_OBJECT_RELEASED,
    S1_GPU_OBJECT_REBIND_PENDING,
    S1_GPU_OBJECT_REBIND_FAILED,
    S1_GPU_OBJECT_NO_PENDING,
    S1_GPU_OBJECT_NULL,
    S1_GPU_OBJECT_BAD_RAM,
    S1_GPU_OBJECT_HEADER_CHANGED,
    S1_GPU_OBJECT_BAD_CONTEXT,
    S1_GPU_OBJECT_BAD_CODE,
    S1_GPU_OBJECT_BAD_EVENT,
    S1_GPU_OBJECT_EVENT_LIMIT,
    S1_GPU_OBJECT_SLOT_LIMIT,
    S1_GPU_OBJECT_BYTE_LIMIT,
    S1_GPU_OBJECT_REUSED,
    S1_GPU_OBJECT_REBIND_STARTED,
    S1_GPU_OBJECT_REBIND_FINISHED
} S1GPUObjectReason;

typedef struct S1GPUObjectRecord {
    uint32_t address;
    uint64_t generation, observed_event, invalidated_event;
    unsigned kind;                 /* 'W' or 'D'; no format interpretation */
    unsigned event, invalidated_reason;
    bool known_live, pending_rebind, header_valid;
    int pending_cpu;
    uint64_t pending_event;
    uint32_t source_r5, source_offset_r6;
    uint64_t source_generation;     /* observed register relation only */
    bool source_known_live;
    uint8_t raw[S1_GPU_OBJECT_W_BYTES];
    uint8_t submit_raw[S1_GPU_OBJECT_W_BYTES];
    bool submit_valid;
} S1GPUObjectRecord;

typedef struct S1GPUObjectObservation {
    unsigned event, reason;
    int cpu_index;
    uint32_t fixed_pc, diagnostic_pc, address, regs[16];
    uint64_t generation, previous_generation;
    bool known_live_before, registered, code_valid, header_valid;
    bool release_preserves_storage; /* This event only; never allocation ownership. */
    uint8_t code[16], raw[S1_GPU_OBJECT_W_BYTES];
} S1GPUObjectObservation;

typedef struct S1GPUObjects {
    S1GPUObjectRecord objects[S1_GPU_OBJECT_CAP];
    S1GPUObjectObservation events[S1_GPU_OBJECT_EVENT_CAP];
    unsigned object_count, event_count, live_count;
    unsigned poison_reason;
    bool poisoned;
    uint64_t next_generation, bytes_read, submit_count;
    unsigned last_submit_live;
    bool last_submit_valid;
} S1GPUObjects;

/* Read architectural core registers through QEMU's target-neutral CPU class
 * interface. The common device TU must not include target/arm/cpu.h: that
 * header is restricted to COMPILING_PER_TARGET builds. ARM's GDB register
 * numbering exposes r0-r15 and CPSR at 25; plugin event identity is still
 * supplied separately by the fixed instruction hook. */
static inline bool s1_gpu_objects_arm_regs(CPUState *cpu, uint32_t regs[16],
                                           bool *thumb)
{
    if (!cpu || !cpu->cc || !cpu->cc->gdb_read_register) return false;
    GByteArray *buf = g_byte_array_new();
    bool ok = true;
    for (unsigned i = 0; i < 16; i++) {
        g_byte_array_set_size(buf, 0);
        if (gdb_read_register(cpu, buf, i) != 4 || buf->len != 4) {
            ok = false;
            break;
        }
        regs[i] = ldl_le_p(buf->data);
    }
    if (ok) {
        g_byte_array_set_size(buf, 0);
        if (gdb_read_register(cpu, buf, 25) != 4 || buf->len != 4) {
            ok = false;
        } else {
            *thumb = (ldl_le_p(buf->data) & (1u << 5)) != 0;
        }
    }
    g_byte_array_free(buf, true);
    return ok;
}

static inline void s1_gpu_objects_invalidate(S1GPUObjects *o,
                                            S1GPUObjectRecord *r,
                                            unsigned reason)
{
    if (r->known_live) {
        r->known_live = false;
        o->live_count--;
    }
    r->pending_rebind = false;
    r->submit_valid = false;
    r->invalidated_event = o->event_count;
    r->invalidated_reason = reason;
    o->last_submit_valid = false;
    /* A source relation is evidence, never an inferred ownership chain. */
    for (unsigned i = 0; i < o->object_count; i++) {
        S1GPUObjectRecord *v = &o->objects[i];
        if (v->source_r5 == r->address &&
            v->source_generation == r->generation) {
            v->source_known_live = false;
        }
    }
}

static inline void s1_gpu_objects_poison(S1GPUObjects *o, unsigned reason)
{
    if (!o->poisoned) {
        o->poisoned = true;
        o->poison_reason = reason;
    }
    for (unsigned i = 0; i < o->object_count; i++) {
        s1_gpu_objects_invalidate(o, &o->objects[i], reason);
    }
    o->last_submit_valid = false;
}

static inline S1GPUObjectRecord *s1_gpu_objects_find(S1GPUObjects *o,
                                                   unsigned kind,
                                                   uint32_t address)
{
    for (unsigned i = 0; i < o->object_count; i++) {
        if (o->objects[i].kind == kind && o->objects[i].address == address) {
            return &o->objects[i];
        }
    }
    return NULL;
}

/* Every covered CPU page must be identity mapped to the exact RAM bank and
 * backing offset. Direct RAM copies after validation cannot invoke MMIO. The
 * machine owns high/low throughout device lifetime; neither bank is an alias. */
static inline bool s1_gpu_objects_read(S1GPUObjects *o, CPUState *cpu,
                                       MemoryRegion *high, MemoryRegion *low,
                                       uint32_t address, void *dst, size_t size,
                                       bool code)
{
    uint64_t a = address, end = a + size;
    uint64_t base = (address & 0x80000000u) ? 0x80000000ULL : 0;
    MemoryRegion *bank = base ? high : low;
    uint64_t first = code ? 0x00130000ULL : base + 0x02000000ULL;
    uint64_t limit = code ? 0x00f50000ULL : base + 0x16100000ULL;

    if (o->poisoned || cpu != current_cpu || !cpu || !bank || !size ||
        a < first || end > limit || end > UINT32_MAX ||
        (code && base) || !memory_region_is_ram(bank)) {
        return false;
    }
    if (o->bytes_read > S1_GPU_OBJECT_BYTE_CAP ||
        size > S1_GPU_OBJECT_BYTE_CAP - o->bytes_read) {
        s1_gpu_objects_poison(o, S1_GPU_OBJECT_BYTE_LIMIT);
        return false;
    }
    for (uint64_t p = a; p < end; p = (p | 4095ULL) + 1) {
        hwaddr offset, count = MIN(end - p, 4096 - (p & 4095ULL));
        hwaddr span = count;
        MemoryRegion *mr = address_space_translate(&address_space_memory, p,
            &offset, &span, false, MEMTXATTRS_UNSPECIFIED);
        if (mr != bank || !memory_region_is_ram(mr) || offset != p - base ||
            span < count ||
            cpu_get_phys_page_debug(cpu, p & ~4095ULL) != (p & ~4095ULL)) {
            return false;
        }
    }
    memcpy(dst, (const uint8_t *)memory_region_get_ram_ptr(bank) + a - base,
           size);
    o->bytes_read += size;
    if (o->bytes_read == S1_GPU_OBJECT_BYTE_CAP) {
        s1_gpu_objects_poison(o, S1_GPU_OBJECT_BYTE_LIMIT);
        return false;
    }
    return true;
}

static inline uint32_t s1_gpu_objects_fixed_pc(unsigned event)
{
    static const uint32_t pcs[] = {
        0, 0x003bef20, 0x003d4f2c, 0x003d5288, 0x003d4f9e,
        0x003d50b6, 0x003d5166, 0x003d5284, 0x003d517e
    };
    return event < ARRAY_SIZE(pcs) ? pcs[event] : 0;
}

static inline bool s1_gpu_objects_code(S1GPUObjects *o, CPUState *cpu,
                                       MemoryRegion *high, MemoryRegion *low,
                                       S1GPUObjectObservation *e)
{
    static const uint8_t expected[8][16] = {
        {0x20,0x46,0xbd,0xe8,0xf0,0x9f,0xa0,0x69,0x08,0xb1,0x16,0xf0,0xad,0xf9,0x20,0x6a},
        {0x20,0x46,0xcc,0xe5,0x70,0xb5,0x0e,0x46,0x05,0x46,0x00,0xf0,0x62,0xfb,0x00,0x28},
        {0x2d,0xe9,0xf0,0x4f,0x87,0xb0,0x04,0x46,0x00,0xf0,0xb5,0xf9,0x00,0x28,0x7d,0xd0},
        {0x20,0x46,0x70,0xbd,0x10,0xb5,0x04,0x46,0x00,0xf0,0x2a,0xfb,0x00,0x28,0x09,0xd0},
        {0x20,0x46,0x07,0xe5,0x5f,0xea,0x08,0x00,0x66,0x60,0x03,0xd1,0x29,0x46,0x30,0x46},
        {0x20,0x46,0xe4,0xe7,0x5f,0xea,0x09,0x00,0x66,0x60,0x03,0xd1,0x29,0x46,0x30,0x46},
        {0x38,0x46,0x55,0xe7,0x2d,0xe9,0xf0,0x4f,0x87,0xb0,0x04,0x46,0x00,0xf0,0xb5,0xf9},
        {0x2d,0xe9,0xf0,0x47,0x00,0x27,0x1e,0x46,0x90,0x46,0x89,0x46,0x04,0x46,0x00,0xf0}
    };
    e->fixed_pc = s1_gpu_objects_fixed_pc(e->event);
    if (!e->fixed_pc || !s1_gpu_objects_read(o, cpu, high, low, e->fixed_pc,
                                            e->code, sizeof(e->code), true)) {
        return false;
    }
    e->code_valid = !memcmp(e->code, expected[e->event - 1], sizeof(e->code));
    return e->code_valid;
}

/* Narrow, pinned derived-view release classification. The record is still
 * retired below, regardless of this result. No new generation or permission is
 * inferred from the surviving source relation. Only this release observation
 * retains the proof, so later address reuse cannot overwrite its meaning. */
static inline void s1_gpu_objects_release_view(S1GPUObjects *o, CPUState *cpu,
                                              MemoryRegion *high, MemoryRegion *low,
                                              S1GPUObjectRecord *r,
                                              S1GPUObjectObservation *e)
{
    if (!r || !r->known_live || !r->header_valid || r->pending_rebind ||
        r->event != S1_GPU_OBJECT_D_DERIVED || !r->source_known_live ||
        r->source_offset_r6 || !r->generation || !r->source_generation ||
        (r->address & 3)) {
        return;
    }
    S1GPUObjectRecord *source = s1_gpu_objects_find(o, 'D', r->source_r5);
    if (!source || source == r || !source->known_live || !source->header_valid ||
        source->pending_rebind || source->generation != r->source_generation ||
        memcmp(r->raw + 4, source->raw + 4, 16) ||
        ldl_le_p(r->raw + 0x14) != 0x01008201u ||
        ldl_le_p(r->raw) || ldl_le_p(r->raw + 0x18) ||
        ldl_le_p(r->raw + 0x1c) || ldl_le_p(r->raw + 0x20) ||
        ldl_le_p(r->raw + 0x24)) {
        return;
    }
    /* At the validated release entry, before any guest release instruction.
     * Every byte uses the existing identity-map and cumulative read budget. */
    if (!s1_gpu_objects_read(o, cpu, high, low, r->address, e->raw,
                             S1_GPU_OBJECT_D_BYTES, false)) {
        return;
    }
    e->release_preserves_storage = !memcmp(r->raw, e->raw, S1_GPU_OBJECT_D_BYTES);
    e->header_valid = e->release_preserves_storage;
}

/* Return true only for a newly recorded complete header. False includes valid
 * release/entry/failure observations; inspect the bounded event's reason. */
static inline bool s1_gpu_objects_event(S1GPUObjects *o, CPUState *cpu,
                                        MemoryRegion *high, MemoryRegion *low,
                                        unsigned event)
{
    S1GPUObjectObservation *e;
    S1GPUObjectRecord *r;
    unsigned kind = event == S1_GPU_OBJECT_W_CTOR ? 'W' : 'D';
    bool pending = false;
    uint64_t source_generation = 0;
    bool source_known_live = false;
    uint32_t regs[16];
    bool thumb = false;

    o->last_submit_valid = false;
    if (o->poisoned) {
        /* All live/pending metadata was already invalidated, including frees
         * arriving after exhaustion. No budget-dependent stale permission. */
        return false;
    }
    if (o->event_count >= S1_GPU_OBJECT_EVENT_CAP) {
        s1_gpu_objects_poison(o, S1_GPU_OBJECT_EVENT_LIMIT);
        return false;
    }
    e = &o->events[o->event_count++];
    e->event = event;
    e->cpu_index = cpu ? cpu->cpu_index : -1;
    if (cpu != current_cpu || !cpu) {
        e->reason = S1_GPU_OBJECT_BAD_CONTEXT;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    if (!s1_gpu_objects_arm_regs(cpu, regs, &thumb)) {
        e->reason = S1_GPU_OBJECT_BAD_CONTEXT;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    memcpy(e->regs, regs, sizeof(e->regs));
    e->diagnostic_pc = e->regs[15];
    if (!s1_gpu_objects_fixed_pc(event)) {
        e->reason = S1_GPU_OBJECT_BAD_EVENT;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    e->address = (event == S1_GPU_OBJECT_D_RELEASE ||
                  event == S1_GPU_OBJECT_D_REBIND_ENTRY) ? e->regs[0] : e->regs[4];
    r = s1_gpu_objects_find(o, kind, e->address);
    if (r) {
        e->known_live_before = r->known_live;
        e->previous_generation = r->generation;
        pending = r->pending_rebind && r->pending_cpu == cpu->cpu_index;
    }
    if (event == S1_GPU_OBJECT_D_DERIVED) {
        S1GPUObjectRecord *source = s1_gpu_objects_find(o, 'D', e->regs[5]);
        if (source) {
            source_generation = source->generation;
            source_known_live = source->known_live && source->address != e->address;
        }
    }
    if (event == S1_GPU_OBJECT_D_RELEASE) {
        /* A known derived view may be inspected BEFORE retirement, but only
         * after the same event, CPU/Thumb, code and lifetime-budget checks. */
        if (o->event_count == S1_GPU_OBJECT_EVENT_CAP || !thumb) {
            e->reason = !thumb ? S1_GPU_OBJECT_BAD_CONTEXT : S1_GPU_OBJECT_EVENT_LIMIT;
            s1_gpu_objects_poison(o, e->reason);
            return false;
        }
        if (!s1_gpu_objects_code(o, cpu, high, low, e)) {
            e->reason = o->poisoned ? o->poison_reason : S1_GPU_OBJECT_BAD_CODE;
            s1_gpu_objects_poison(o, e->reason);
            return false;
        }
        s1_gpu_objects_release_view(o, cpu, high, low, r, e);
    }
    /* Every release still invalidates its record, including failed proofs.
     * Reuse and BOTH rebind edges invalidate before any RAM read. The same
     * address changing type also retires its previous interpretation. */
    for (unsigned i = 0; i < o->object_count; i++) {
        if (o->objects[i].address == e->address) {
            unsigned reason = event == S1_GPU_OBJECT_D_RELEASE ? S1_GPU_OBJECT_RELEASED :
                event == S1_GPU_OBJECT_D_REBIND_ENTRY ? S1_GPU_OBJECT_REBIND_STARTED :
                event == S1_GPU_OBJECT_D_REBIND_EXIT ? S1_GPU_OBJECT_REBIND_FINISHED :
                S1_GPU_OBJECT_REUSED;
            s1_gpu_objects_invalidate(o, &o->objects[i], reason);
        }
    }
    if (event == S1_GPU_OBJECT_D_RELEASE) {
        e->reason = o->poisoned ? o->poison_reason : S1_GPU_OBJECT_RELEASED;
        return false;
    }
    if (o->event_count == S1_GPU_OBJECT_EVENT_CAP) {
        e->reason = S1_GPU_OBJECT_EVENT_LIMIT;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    if (!thumb) {
        e->reason = S1_GPU_OBJECT_BAD_CONTEXT;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    if (!s1_gpu_objects_code(o, cpu, high, low, e)) {
        e->reason = o->poisoned ? o->poison_reason : S1_GPU_OBJECT_BAD_CODE;
        s1_gpu_objects_poison(o, e->reason);
        return false;
    }
    if (!e->address) {
        e->reason = S1_GPU_OBJECT_NULL;
        return false;
    }
    if (event == S1_GPU_OBJECT_D_REBIND_EXIT && (!pending || e->regs[7])) {
        e->reason = e->regs[7] ? S1_GPU_OBJECT_REBIND_FAILED : S1_GPU_OBJECT_NO_PENDING;
        return false;
    }
    if (!r) {
        if (o->object_count == S1_GPU_OBJECT_CAP) {
            e->reason = S1_GPU_OBJECT_SLOT_LIMIT;
            s1_gpu_objects_poison(o, e->reason);
            return false;
        }
        r = &o->objects[o->object_count++];
        r->address = e->address;
        r->kind = kind;
    }
    if (event == S1_GPU_OBJECT_D_REBIND_ENTRY) {
        r->pending_rebind = true;
        r->pending_cpu = cpu->cpu_index;
        r->pending_event = o->event_count;
        e->reason = S1_GPU_OBJECT_REBIND_PENDING;
        return false;              /* No header read at rebind entry. */
    }
    e->generation = r->generation = ++o->next_generation;
    r->observed_event = o->event_count;
    r->event = event;
    r->source_r5 = r->source_offset_r6 = 0;
    r->source_generation = 0;
    r->source_known_live = false;
    r->header_valid = false;
    memset(r->raw, 0, sizeof(r->raw));
    memset(r->submit_raw, 0, sizeof(r->submit_raw));
    if (event == S1_GPU_OBJECT_D_DERIVED) {
        r->source_r5 = e->regs[5];
        r->source_offset_r6 = e->regs[6];
        r->source_generation = source_generation;
        r->source_known_live = source_known_live;
    }
    size_t size = kind == 'W' ? S1_GPU_OBJECT_W_BYTES : S1_GPU_OBJECT_D_BYTES;
    if ((e->address & 3) ||
        !s1_gpu_objects_read(o, cpu, high, low, e->address, e->raw, size, false)) {
        e->reason = o->poisoned ? o->poison_reason : S1_GPU_OBJECT_BAD_RAM;
        return false;
    }
    memcpy(r->raw, e->raw, size);
    e->header_valid = e->registered = r->known_live = r->header_valid = true;
    e->reason = S1_GPU_OBJECT_OK;
    o->live_count++;
    /* No W field decoding, D allocation requirement, D+0x20 parent inference,
     * DMA/pixel reads, candidate promotion or target authorization. */
    return true;
}

/* At most one live header per event can be reread; bytes remain the tighter
 * lifetime bound and are never replenished. A mutation or mapping failure invalidates
 * that generation. Raw constructor/event evidence remains intact. This is a freshness
 * observation, never a GPU admission. */
static inline bool s1_gpu_objects_submit(S1GPUObjects *o, CPUState *cpu,
                                         MemoryRegion *high, MemoryRegion *low)
{
    bool valid = true;
    o->last_submit_valid = false;
    o->last_submit_live = 0;
    if (o->poisoned) {
        return false;
    }
    uint32_t regs[16];
    bool thumb = false;
    if (!cpu || cpu != current_cpu || !s1_gpu_objects_arm_regs(cpu, regs, &thumb) ||
        !thumb) {
        s1_gpu_objects_poison(o, S1_GPU_OBJECT_BAD_CONTEXT);
        return false;
    }
    /* submit_count cannot wrap before the lifetime read budget is exhausted:
     * empty snapshots do not consume a sequence number or count as valid. */
    if (!o->live_count) {
        return false;
    }
    o->submit_count++;
    for (unsigned i = 0; i < o->object_count; i++) {
        S1GPUObjectRecord *r = &o->objects[i];
        if (!r->known_live) {
            continue;
        }
        size_t size = r->kind == 'W' ? S1_GPU_OBJECT_W_BYTES : S1_GPU_OBJECT_D_BYTES;
        if (!s1_gpu_objects_read(o, cpu, high, low, r->address,
                                 r->submit_raw, size, false)) {
            s1_gpu_objects_invalidate(o, r, S1_GPU_OBJECT_BAD_RAM);
            valid = false;
        } else if (memcmp(r->raw, r->submit_raw, size)) {
            s1_gpu_objects_invalidate(o, r, S1_GPU_OBJECT_HEADER_CHANGED);
            valid = false;
        } else {
            r->submit_valid = true;
            o->last_submit_live++;
        }
        if (o->poisoned) {
            o->last_submit_live = 0;
            return false;
        }
    }
    o->last_submit_valid = valid;
    return valid;
}

#endif /* S1_GPU_OBJECTS_H */
