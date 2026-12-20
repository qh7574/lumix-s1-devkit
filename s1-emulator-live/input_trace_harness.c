/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Standalone, non-QEMU smoke harness for input_trace.h. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <sys/mman.h>

typedef uint64_t hwaddr;
typedef struct GByteArray {
    uint8_t *data;
    unsigned len;
    unsigned capacity;
} GByteArray;

typedef struct CPUState {
    int cpu_index;
    struct { int gdb_read_register; } *cc;
} CPUState;

typedef struct MemoryRegion {
    uint8_t *ram;
    uint64_t size;
    bool ram_region;
} MemoryRegion;

typedef struct AddressSpace { int unused; } AddressSpace;
typedef struct MemTxAttrs { int unused; } MemTxAttrs;
#define MEMTXATTRS_UNSPECIFIED ((MemTxAttrs){0})
#define MIN(a, b) ((a) < (b) ? (a) : (b))

static CPUState mock_cpu;
static CPUState *current_cpu = &mock_cpu;
static AddressSpace address_space_memory;
static MemoryRegion *mock_low;
static MemoryRegion *mock_high;
static uint32_t mock_regs[26];
static bool mock_translate_failure;
static bool mock_phys_failure;
static struct { int gdb_read_register; } mock_cpu_class;

static GByteArray *g_byte_array_new(void)
{
    GByteArray *a = calloc(1, sizeof(*a));
    if (a) {
        a->capacity = 8;
        a->data = malloc(a->capacity);
        if (!a->data) { free(a); return NULL; }
    }
    return a;
}

static void g_byte_array_set_size(GByteArray *a, unsigned n)
{
    if (n > a->capacity) {
        uint8_t *p = realloc(a->data, n);
        if (!p) { a->len = 0; return; }
        a->data = p;
        a->capacity = n;
    }
    a->len = n;
}

static void g_byte_array_free(GByteArray *a, bool free_segment)
{
    if (a) { if (free_segment) free(a->data); free(a); }
}

static int gdb_read_register(CPUState *cpu, GByteArray *buf, int reg)
{
    if (cpu != current_cpu || reg < 0 || reg >= 26) return 0;
    g_byte_array_set_size(buf, 4);
    if (buf->len != 4) return 0;
    uint32_t value = mock_regs[reg];
    buf->data[0] = value;
    buf->data[1] = value >> 8;
    buf->data[2] = value >> 16;
    buf->data[3] = value >> 24;
    return 4;
}

static uint32_t ldl_le_p(const void *ptr)
{
    const uint8_t *p = ptr;
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 |
           (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

static bool memory_region_is_ram(MemoryRegion *mr)
{
    return mr && mr->ram_region;
}

static void *memory_region_get_ram_ptr(MemoryRegion *mr)
{
    return mr->ram;
}

static MemoryRegion *address_space_translate(AddressSpace *as, uint64_t addr,
                                              hwaddr *offset, hwaddr *len,
                                              bool is_write, MemTxAttrs attrs)
{
    (void)as; (void)len; (void)is_write; (void)attrs;
    if (mock_translate_failure) return NULL;
    bool high = (addr & UINT64_C(0x80000000)) != 0;
    *offset = addr - (high ? UINT64_C(0x80000000) : 0);
    return high ? mock_high : mock_low;
}

static uint64_t cpu_get_phys_page_debug(CPUState *cpu, uint64_t page)
{
    if (mock_phys_failure || cpu != current_cpu) return UINT64_MAX;
    return page;
}

static inline uint16_t lduw_le_p(const void *ptr)
{
    const uint8_t *p = (const uint8_t *)ptr;
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

#include "input_trace.h"

static const uint8_t scan_bytes[16] = {
    0x26, 0x4a, 0x01, 0x46, 0x00, 0x20, 0x12, 0x88,
    0xd2, 0x06, 0x01, 0xd4, 0x41, 0xf2, 0x00, 0x00,
};
static const uint8_t filter_bytes[16] = {
    0x70, 0xb5, 0x1b, 0x24, 0xf9, 0x4b, 0x05, 0x46,
    0x00, 0x20, 0x02, 0x46, 0x53, 0xf8, 0x32, 0x60,
};
static const uint8_t router_bytes[16] = {
    0x2d, 0xe9, 0xf0, 0x41, 0x90, 0x46, 0x0d, 0x46,
    0x04, 0x46, 0xff, 0xf7, 0xb8, 0xff, 0xdf, 0xf0,
};

static void put32(uint32_t address, uint32_t value)
{
    uint8_t *p = mock_low->ram + address;
    p[0] = value; p[1] = value >> 8; p[2] = value >> 16; p[3] = value >> 24;
}

static void set_worst_values(void)
{
    for (unsigned i = 0; i < 16; i++) mock_regs[i] = UINT32_MAX;
    mock_regs[25] = 1u << 5;
    put32(0x26d6e2c, UINT32_MAX); put32(0x2a6ab50, UINT32_MAX);
    put32(0x28e8f74, UINT32_MAX);
    for (unsigned i = 0; i < 5; i++) put32(0x2918040 + 4 * i, UINT32_MAX);
    put32(0x26d17a0, UINT32_MAX); put32(0x26d5cd0, UINT32_MAX);
    put32(0x26d222c, UINT32_MAX); put32(0x26d2228, UINT32_MAX);
    mock_low->ram[0x29009d5] = 255; mock_low->ram[0x29009d6] = 255;
}

static void setup(void)
{
    const size_t bank_size = 0x16100000u;
    mock_low = calloc(1, sizeof(*mock_low));
    mock_high = calloc(1, sizeof(*mock_high));
    if (!mock_low || !mock_high) exit(90);
    mock_low->size = mock_high->size = bank_size;
    mock_low->ram_region = mock_high->ram_region = true;
    mock_low->ram = mmap(NULL, bank_size, PROT_READ | PROT_WRITE,
                         MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    mock_high->ram = mmap(NULL, bank_size, PROT_READ | PROT_WRITE,
                          MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (mock_low->ram == MAP_FAILED || mock_high->ram == MAP_FAILED) exit(91);
    mock_cpu.cpu_index = 0;
    mock_cpu.cc = &mock_cpu_class;
    mock_cpu_class.gdb_read_register = 1;
    for (unsigned i = 0; i < 26; i++) mock_regs[i] = i + 0x100;
    mock_regs[25] = 1u << 5;
    memcpy(mock_low->ram + S1_LIVE_INPUT_SCAN_PC, scan_bytes, sizeof(scan_bytes));
    memcpy(mock_low->ram + S1_LIVE_INPUT_FILTER_PC, filter_bytes, sizeof(filter_bytes));
    memcpy(mock_low->ram + S1_LIVE_INPUT_ROUTER_PC, router_bytes, sizeof(router_bytes));
    memset(mock_low->ram + 0x26c6a8c, 0x5a, 12);
    put32(0x26d6e2c, 1234);
    put32(0x2a6ab50, 0x12345678);
    put32(0x28e8f74, 0x87654321);
    put32(0x26c6abc, 0x21);
    put32(0x26d1da4, 0);
    put32(0x26d1da8, 1);
    for (unsigned i = 0; i < 5; i++) put32(0x2918040 + 4 * i, i);
    put32(0x26d17a0, 1); put32(0x26d5cd0, 2);
    put32(0x26d222c, 3); put32(0x26d2228, 4);
    mock_low->ram[0x29009d5] = 5; mock_low->ram[0x29009d6] = 6;
}

static int emit(unsigned event)
{
    s1_live_input_event(&mock_cpu, mock_high, mock_low, event);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    setup();
    const char *mode = argv[1];
    if (!strcmp(mode, "valid")) {
        if (emit(100) || emit(101) || emit(102)) return 3;
    } else if (!strcmp(mode, "code_bad")) {
        mock_low->ram[S1_LIVE_INPUT_SCAN_PC + 2] ^= 1;
        emit(100);
    } else if (!strcmp(mode, "cpu_bad")) {
        mock_cpu.cpu_index = 4; emit(100);
    } else if (!strcmp(mode, "thumb_bad")) {
        mock_regs[25] = 0; emit(100);
    } else if (!strcmp(mode, "ram_bad")) {
        mock_translate_failure = true; emit(100);
    } else if (!strcmp(mode, "worst")) {
        set_worst_values();
        emit(100);
    } else if (!strcmp(mode, "event_cap")) {
        emit(102);
        s1_live_input_trace_state.records = S1_LIVE_INPUT_TRACE_MAX_EVENTS - 1;
        put32(0x2a6ab50, 1);
        emit(102);
        if (!s1_live_input_trace_state.disabled ||
            s1_live_input_trace_state.records > S1_LIVE_INPUT_TRACE_MAX_EVENTS)
            return 5;
    } else if (!strcmp(mode, "byte_cap")) {
        emit(100);
        s1_live_input_trace_state.bytes = S1_LIVE_INPUT_TRACE_MAX_BYTES - 1;
        if (s1_live_input_trace_write("xx", 2) ||
            !s1_live_input_trace_state.disabled) return 6;
    } else if (!strcmp(mode, "bad_event")) {
        emit(999);
    } else {
        return 4;
    }
    fflush(stdout);
    return 0;
}
