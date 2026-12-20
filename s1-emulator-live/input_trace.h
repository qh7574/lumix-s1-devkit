/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef S1_LIVE_INPUT_TRACE_H
#define S1_LIVE_INPUT_TRACE_H

/*
 * Read-only CENTER boundary trace for the GPU051 live-display variant.
 *
 * This header deliberately has no S1GPU dependency.  The caller supplies the
 * current CPU and the two already-authenticated RAM regions.  Every read is
 * checked page by page before memcpy; no QEMU object accounting or guest write
 * path is used.
 */
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define S1_LIVE_INPUT_TRACE_SCHEMA "s1-live-input-v1"
#define S1_LIVE_INPUT_TRACE_MAX_BYTES (512u * 1024u)
#define S1_LIVE_INPUT_TRACE_MAX_EVENTS 1024u
#define S1_LIVE_INPUT_TRACE_LINE_BYTES 768u

#define S1_LIVE_INPUT_SCAN_PC   UINT32_C(0x002e35e4)
#define S1_LIVE_INPUT_FILTER_PC UINT32_C(0x002e1b1a)
#define S1_LIVE_INPUT_ROUTER_PC UINT32_C(0x0049be76)

/* Local identity only. The runner must separately pin the complete program:
 * SHA256 1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06,
 * PROGRAM_BASE 0x130000. The plugin PC binding is authoritative; TCG's r15 is
 * diagnostic and may refer to the beginning of the translated block. */
static const uint8_t s1_live_input_scan_code[16] = {
    0x26, 0x4a, 0x01, 0x46, 0x00, 0x20, 0x12, 0x88,
    0xd2, 0x06, 0x01, 0xd4, 0x41, 0xf2, 0x00, 0x00,
};
static const uint8_t s1_live_input_filter_code[16] = {
    0x70, 0xb5, 0x1b, 0x24, 0xf9, 0x4b, 0x05, 0x46,
    0x00, 0x20, 0x02, 0x46, 0x53, 0xf8, 0x32, 0x60,
};
static const uint8_t s1_live_input_router_code[16] = {
    0x2d, 0xe9, 0xf0, 0x41, 0x90, 0x46, 0x0d, 0x46,
    0x04, 0x46, 0xff, 0xf7, 0xb8, 0xff, 0xdf, 0xf0,
};

typedef struct S1LiveInputTraceState {
    int fd;
    bool initialized;
    bool disabled;
    unsigned records;
    uint64_t bytes;
    uint64_t seq;
} S1LiveInputTraceState;

static S1LiveInputTraceState s1_live_input_trace_state = {
    .fd = -1,
};
typedef struct S1LiveInputSnapshot {
    uint32_t raw, logical, route;
    uint32_t busy[2], masks[5], gate[6];
    uint8_t scene[12], region[5];
} S1LiveInputSnapshot;

static bool s1_live_input_have_state[3];
static S1LiveInputSnapshot s1_live_input_last_state[3];
static uint32_t s1_live_input_last_tick[3];

static void s1_live_input_trace_close(void)
{
    if (s1_live_input_trace_state.fd >= 0) {
        close(s1_live_input_trace_state.fd);
        s1_live_input_trace_state.fd = -1;
    }
}

static void s1_live_input_trace_disable(void)
{
    s1_live_input_trace_state.disabled = true;
    s1_live_input_trace_close();
}

static bool s1_live_input_trace_open(void)
{
    const char *path;
    struct stat st;
    int fd;

    if (s1_live_input_trace_state.initialized ||
        s1_live_input_trace_state.disabled) {
        return s1_live_input_trace_state.fd >= 0;
    }
    s1_live_input_trace_state.initialized = true;
    path = getenv("S1_LIVE_INPUT_TRACE");
    if (!path || !*path) {
        s1_live_input_trace_disable();
        return false;
    }
    fd = open(path, O_WRONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0 || fstat(fd, &st) < 0 || !S_ISREG(st.st_mode) ||
        st.st_uid != geteuid() || (st.st_mode & 0777) != 0600 ||
        st.st_nlink != 1 || st.st_size != 0) {
        if (fd >= 0) {
            close(fd);
        }
        s1_live_input_trace_disable();
        return false;
    }
    s1_live_input_trace_state.fd = fd;
    if (atexit(s1_live_input_trace_close) != 0) {
        s1_live_input_trace_disable();
        return false;
    }
    return true;
}

static bool s1_live_input_trace_write(const char *line, size_t length)
{
    S1LiveInputTraceState *s = &s1_live_input_trace_state;
    ssize_t written;

    if (s->fd < 0 || s->disabled || !line || !length ||
        length > S1_LIVE_INPUT_TRACE_LINE_BYTES ||
        s->records >= S1_LIVE_INPUT_TRACE_MAX_EVENTS ||
        length > S1_LIVE_INPUT_TRACE_MAX_BYTES - s->bytes) {
        s1_live_input_trace_disable();
        return false;
    }
    /* One write, deliberately no retry.  A short write disables the trace. */
    written = write(s->fd, line, length);
    if (written != (ssize_t)length) {
        s1_live_input_trace_disable();
        return false;
    }
    s->records++;
    s->bytes += length;
    return true;
}

static void s1_live_input_trace_fail(unsigned event, const char *reason)
{
    S1LiveInputTraceState *s = &s1_live_input_trace_state;
    char line[S1_LIVE_INPUT_TRACE_LINE_BYTES];
    struct timespec now;
    uint64_t ns = 0;
    int length;

    if (s->disabled || s->fd < 0) {
        return;
    }
    if (!clock_gettime(CLOCK_MONOTONIC, &now)) {
        ns = (uint64_t)now.tv_sec * UINT64_C(1000000000) +
             (uint64_t)now.tv_nsec;
    }
    s->seq++;
    length = snprintf(line, sizeof(line),
        "{\"schema\":\"%s\",\"seq\":%" PRIu64
        ",\"monotonic_ns\":%" PRIu64 ",\"event\":%u"
        ",\"disabled\":1,\"reason\":\"%s\"}\n",
        S1_LIVE_INPUT_TRACE_SCHEMA, s->seq, ns, event,
        reason ? reason : "unknown");
    if (length <= 0 || (size_t)length >= sizeof(line) ||
        !s1_live_input_trace_write(line, (size_t)length)) {
        s1_live_input_trace_disable();
        return;
    }
    s1_live_input_trace_disable();
}

static bool s1_live_input_arm_regs(CPUState *cpu, uint32_t regs[16],
                                   bool *thumb)
{
    GByteArray *buf;
    bool ok = true;

    if (!cpu || !cpu->cc || !cpu->cc->gdb_read_register || !regs || !thumb) {
        return false;
    }
    buf = g_byte_array_new();
    if (!buf) {
        return false;
    }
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
            *thumb = (ldl_le_p(buf->data) & (UINT32_C(1) << 5)) != 0;
        }
    }
    g_byte_array_free(buf, true);
    return ok;
}

/* Read only an identity-mapped RAM span.  This intentionally does not use the
 * GPU object reader, so a rejected trace cannot poison or count GPU objects. */
static bool s1_live_input_ram_read(CPUState *cpu, MemoryRegion *high,
                                   MemoryRegion *low, uint32_t address,
                                   void *dst, size_t size, bool code)
{
    uint64_t a = address, end = a + size;
    uint64_t base = (address & UINT32_C(0x80000000)) ?
                    UINT64_C(0x80000000) : 0;
    uint64_t first = code ? UINT64_C(0x00130000) : base + UINT64_C(0x02000000);
    uint64_t limit = code ? UINT64_C(0x00f50000) : base + UINT64_C(0x16100000);
    MemoryRegion *bank = base ? high : low;

    if (!cpu || cpu != current_cpu || !high || !low || !bank || !dst ||
        !size || end <= a || end > (uint64_t)UINT32_MAX ||
        (code && base) || a < first || end > limit ||
        !memory_region_is_ram(bank)) {
        return false;
    }
    for (uint64_t p = a; p < end; p = (p | UINT64_C(4095)) + 1) {
        hwaddr offset, count = MIN(end - p, UINT64_C(4096) - (p & 4095));
        hwaddr span = count;
        MemoryRegion *mr = address_space_translate(&address_space_memory, p,
            &offset, &span, false, MEMTXATTRS_UNSPECIFIED);
        if (mr != bank || !memory_region_is_ram(mr) || offset != p - base ||
            span < count ||
            cpu_get_phys_page_debug(cpu, p & ~UINT64_C(4095)) !=
                (p & ~UINT64_C(4095))) {
            return false;
        }
    }
    memcpy(dst, (const uint8_t *)memory_region_get_ram_ptr(bank) + a - base,
           size);
    return true;
}

static bool s1_live_input_read_u32(CPUState *cpu, MemoryRegion *high,
                                   MemoryRegion *low, uint32_t address,
                                   uint32_t *value)
{
    uint8_t raw[4];
    if (!s1_live_input_ram_read(cpu, high, low, address, raw, sizeof(raw),
                                false)) {
        return false;
    }
    *value = ldl_le_p(raw);
    return true;
}

static bool s1_live_input_read_u8(CPUState *cpu, MemoryRegion *high,
                                  MemoryRegion *low, uint32_t address,
                                  uint8_t *value)
{
    return s1_live_input_ram_read(cpu, high, low, address, value, 1, false);
}

static void s1_live_input_event(CPUState *cpu, MemoryRegion *high,
                                MemoryRegion *low, unsigned event)
{
    static const char hex[] = "0123456789abcdef";
    const uint8_t *expected;
    const char *kind;
    uint32_t pc;
    uint32_t regs[16];
    uint8_t code[16], scene[12], scene_hex[25], region[5];
    S1LiveInputSnapshot snapshot = {0};
    uint32_t tick, raw, logical, route, busy[2], masks[5];
    uint32_t gate_mode, gate_state, gate_owner, gate_phase;
    uint8_t flag_d5, flag_d6;
    bool thumb;
    struct timespec now;
    uint64_t ns;
    char line[S1_LIVE_INPUT_TRACE_LINE_BYTES];
    int length;

    if (!s1_live_input_trace_open()) {
        return;
    }
    if (event == 100) {
        pc = S1_LIVE_INPUT_SCAN_PC;
        expected = s1_live_input_scan_code;
        kind = "scan";
    } else if (event == 101) {
        pc = S1_LIVE_INPUT_FILTER_PC;
        expected = s1_live_input_filter_code;
        kind = "filter";
    } else if (event == 102) {
        pc = S1_LIVE_INPUT_ROUTER_PC;
        expected = s1_live_input_router_code;
        kind = "router";
    } else {
        s1_live_input_trace_fail(event, "event");
        return;
    }
    if (!cpu || cpu != current_cpu || cpu->cpu_index < 0 ||
        cpu->cpu_index >= 4 || !s1_live_input_arm_regs(cpu, regs, &thumb) ||
        !thumb) {
        s1_live_input_trace_fail(event, "cpu_or_thumb");
        return;
    }
    if (!s1_live_input_ram_read(cpu, high, low, pc, code, sizeof(code), true) ||
        memcmp(code, expected, sizeof(code))) {
        s1_live_input_trace_fail(event, "program_identity");
        return;
    }
    if (s1_live_input_trace_state.records >=
        S1_LIVE_INPUT_TRACE_MAX_EVENTS - 1) {
        s1_live_input_trace_fail(event, "event_cap");
        return;
    }
    if (clock_gettime(CLOCK_MONOTONIC, &now)) {
        s1_live_input_trace_fail(event, "clock");
        return;
    }
    ns = (uint64_t)now.tv_sec * UINT64_C(1000000000) +
         (uint64_t)now.tv_nsec;
#define S1_LIVE_READ32(address, target) \
    do { if (!s1_live_input_read_u32(cpu, high, low, (address), &(target))) \
        goto read_failed; } while (0)
#define S1_LIVE_READ8(address, target) \
    do { if (!s1_live_input_read_u8(cpu, high, low, (address), &(target))) \
        goto read_failed; } while (0)
    if (!s1_live_input_ram_read(cpu, high, low, UINT32_C(0x26c6a8c),
                                scene, sizeof(scene), false)) {
        goto read_failed;
    }
    S1_LIVE_READ32(UINT32_C(0x26d6e2c), tick);
    S1_LIVE_READ32(UINT32_C(0x2a6ab50), raw);
    S1_LIVE_READ32(UINT32_C(0x28e8f74), logical);
    S1_LIVE_READ32(UINT32_C(0x26c6abc), route);
    S1_LIVE_READ32(UINT32_C(0x26d1da4), busy[0]);
    S1_LIVE_READ32(UINT32_C(0x26d1da8), busy[1]);
    for (unsigned i = 0; i < 5; i++) {
        S1_LIVE_READ32(UINT32_C(0x2918040) + i * 4, masks[i]);
    }
    S1_LIVE_READ32(UINT32_C(0x26d17a0), gate_mode);
    S1_LIVE_READ32(UINT32_C(0x26d5cd0), gate_state);
    S1_LIVE_READ32(UINT32_C(0x26d222c), gate_owner);
    S1_LIVE_READ32(UINT32_C(0x26d2228), gate_phase);
    S1_LIVE_READ8(UINT32_C(0x29009d5), flag_d5);
    S1_LIVE_READ8(UINT32_C(0x29009d6), flag_d6);
    if (!s1_live_input_ram_read(cpu, high, low, UINT32_C(0x2903502),
                               region, 2, false) ||
        !s1_live_input_ram_read(cpu, high, low, UINT32_C(0x2905156),
                               region + 2, 2, false) ||
        !s1_live_input_ram_read(cpu, high, low, UINT32_C(0x28ff98e),
                               region + 4, 1, false)) {
        goto read_failed;
    }
    if (route >= 0xfa) {
        goto read_failed;
    }
    /* Preserve gate-only transitions and region selection changes. A bounded
     * 64-tick heartbeat also permits fresh release observations in an otherwise
     * unchanged state; the existing byte and record caps still apply. */
    unsigned state_index = event - 100;
    snapshot.raw = raw;
    snapshot.logical = logical;
    snapshot.route = route;
    memcpy(snapshot.scene, scene, sizeof(scene));
    memcpy(snapshot.busy, busy, sizeof(busy));
    memcpy(snapshot.masks, masks, sizeof(masks));
    snapshot.gate[0] = gate_mode;
    snapshot.gate[1] = gate_state;
    snapshot.gate[2] = gate_owner;
    snapshot.gate[3] = gate_phase;
    snapshot.gate[4] = flag_d5;
    snapshot.gate[5] = flag_d6;
    memcpy(snapshot.region, region, sizeof(region));
    if (s1_live_input_have_state[state_index] &&
        !memcmp(&s1_live_input_last_state[state_index], &snapshot,
                sizeof(snapshot)) &&
        (uint32_t)(tick - s1_live_input_last_tick[state_index]) < 64) {
        return;
    }
    s1_live_input_have_state[state_index] = true;
    s1_live_input_last_state[state_index] = snapshot;
    s1_live_input_last_tick[state_index] = tick;
    for (unsigned i = 0; i < sizeof(scene); i++) {
        scene_hex[2 * i] = hex[scene[i] >> 4];
        scene_hex[2 * i + 1] = hex[scene[i] & 15];
    }
    scene_hex[24] = 0;
    s1_live_input_trace_state.seq++;
    length = snprintf(line, sizeof(line),
        "{\"schema\":\"%s\",\"seq\":%" PRIu64
        ",\"monotonic_ns\":%" PRIu64 ",\"event\":%u"
        ",\"kind\":\"%s\",\"cpu\":%d,\"pc\":\"%08x\""
        ",\"diag_pc\":\"%08x\",\"thumb\":1"
        ",\"r0\":%u,\"r1\":%u,\"r2\":%u,\"r3\":%u"
        ",\"sp\":%u,\"lr\":%u,\"scene\":\"%s\""
        ",\"route\":%u,\"tick\":%u,\"raw\":%u,\"logical\":%u"
        ",\"busy\":[%u,%u],\"mask\":[%u,%u,%u,%u,%u]"
        ",\"gate\":[%u,%u,%u,%u,%u,%u]"
        ",\"region_index\":%u,\"region_mirror\":%u,\"region_option\":%u}\n",
        S1_LIVE_INPUT_TRACE_SCHEMA, s1_live_input_trace_state.seq, ns,
        event, kind, cpu->cpu_index, pc, regs[15], regs[0], regs[1], regs[2],
        regs[3], regs[13], regs[14], scene_hex, route, tick, raw, logical,
        busy[0], busy[1], masks[0], masks[1], masks[2], masks[3], masks[4],
        gate_mode, gate_state, gate_owner, gate_phase, flag_d5, flag_d6,
        lduw_le_p(region), lduw_le_p(region + 2), region[4]);
    if (length <= 0 || (size_t)length >= sizeof(line)) {
        s1_live_input_trace_fail(event, "line_length");
        return;
    }
    if (!s1_live_input_trace_write(line, (size_t)length)) {
        s1_live_input_trace_disable();
    }
#undef S1_LIVE_READ32
#undef S1_LIVE_READ8
    return;

read_failed:
#undef S1_LIVE_READ32
#undef S1_LIVE_READ8
    s1_live_input_trace_fail(event, "ram_identity");
}

#endif
