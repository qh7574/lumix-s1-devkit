/* SPDX-License-Identifier: GPL-2.0-or-later */
/* GPU043 exploratory adapter for the observed S1 boot window only. */
#include "qemu/osdep.h"
#include "exec/address-spaces.h"
#include "exec/memory.h"
#include "hw/core/cpu.h"
#include "hw/irq.h"
#include "hw/qdev-core.h"
#include "qemu/timer.h"
#include "sysemu/reset.h"
#include "mc892_vin.h"
#include "qemu/log.h"
#include "qemu/thread.h"
#include "qemu/qemu-plugin.h"
#include "s1_gpu_objects.h"
#include "s1_gpu.h"
#include "mc892_osd_gpu.h"
#define TILE_BYTES (80u * 48 * 4)
#define TILE0_DMA 0x09ea7200u
#define TILE1_DMA 0x09eaae00u
#define TILE_PA(a) ((a) + 0x80000000u)
static bool gpu_tile_rgba(MC892OSD *s, uint32_t dma, const uint8_t *data, uint32_t target);
static bool gpu_diag21_pair(MC892OSD *s, const uint8_t *g, size_t gn,
                            const uint8_t *p, size_t pn);
static void gpu_diag21_job(MC892OSD *s, unsigned job, const MC892DMPBank *g,
                            const MC892DMPBank *p, unsigned result);
static void gpu_diag23_job(MC892OSD *s, unsigned job, const MC892DMPBank *g,
                           const MC892DMPBank *p, unsigned result);
static void gpu_diag23_failure(MC892OSD *s, const char *stage,
                               uint32_t address, uint64_t bytes, unsigned row);
static void gpu_bitmap_job_context(MC892OSD *s, const MC892DMPBank *g,
                                   const MC892DMPBank *p);
static void gpu_diag47_unsupported(MC892OSD *s, unsigned job, const char *stage,
                                   const MC892DMPBank *g, const MC892DMPBank *p,
                                   const uint8_t *path, size_t pos, size_t end,
                                   unsigned edges, bool edges_valid,
                                   uint64_t budget, uint64_t cost);
#include "dmp_pair.h"

typedef struct {
    uint32_t dma, len;
    const char *sha;
} S1LanePin;

typedef struct { unsigned job; uint32_t dma, bytes; } S1BitmapPin;
static const S1BitmapPin gpu_batch21_bitmaps[] = {
    { 4, 0x09eaea00, 45056 },
    { 5, 0x09eb9a00, 45056 },
    { 6, 0x09ec4a00, 45056 },
    { 7, 0x09ecfa00, 45056 },
    { 8, 0x09edaa00, 45056 },
    { 9, 0x09ee5a00, 45056 },
    { 10, 0x09ef0a00, 45056 },
    { 11, 0x09efba00, 45056 },
    { 12, 0x09f06a00, 45056 },
    { 13, 0x09f11a00, 45056 },
    { 14, 0x09f1ca00, 45056 },
    { 15, 0x09f27a00, 45056 },
    { 16, 0x09f32a00, 45056 },
    { 17, 0x09f3da00, 45056 },
    { 18, 0x09f48a00, 22528 },
    { 19, 0x09f4e200, 45056 },
    { 20, 0x09f59200, 45056 },
    { 21, 0x09f64200, 45056 },
    { 22, 0x09f6f200, 45056 },
    { 23, 0x09f7a200, 45056 },
    { 24, 0x09f85200, 45056 },
    { 25, 0x09f90200, 45056 },
    { 26, 0x09f9b200, 45056 },
    { 27, 0x09fa6200, 45056 },
    { 28, 0x09fb1200, 45056 },
    { 29, 0x09fbc200, 45056 },
    { 30, 0x09fc7200, 45056 },
    { 31, 0x09eaea00, 45056 },
};

#define BITMAP_WITNESS_CAP 33u
#define BITMAP_READ_BUDGET 1239040u
#define BITMAP_ALIAS_CAP 8u
typedef struct {
    unsigned slot;
    uint64_t generation;
    uint8_t raw[S1_GPU_OBJECT_D_BYTES];
    uint8_t submit_raw[S1_GPU_OBJECT_D_BYTES];
} S1BitmapAlias;
typedef struct {
    bool valid;
    unsigned count;
    S1BitmapAlias members[BITMAP_ALIAS_CAP];
} S1BitmapAliasSet;
typedef struct {
    bool valid;
    uint32_t dma, bytes, p152, p156, p158;
    uint32_t g_low, g_high, g_length;
    S1BitmapAliasSet aliases;
    uint64_t sequence;
    char sha[65];
} S1BitmapWitness;

typedef struct {
    bool valid, context_valid, first_use;
    const S1BitmapPin *seed;
    S1BitmapWitness *witness;
    uint32_t dma, bytes, p152, p156, p158;
    uint64_t batch;
    unsigned job;
    S1BitmapAliasSet aliases;
} S1BitmapCurrent;
typedef struct {
    uint64_t batch;
    uint32_t output; /* zero selects the ordinary live display slot */
    S1LanePin lane[2];
} S1BatchPin;

static const S1BatchPin gpu_pins[] = {
    {11, TILE0_DMA, {
        {0x09b7a0c0, 704, "2cc251cf0ab367ffc2324f78040e409d3efe7a21315eacfd3cbd80e3d9a599ad"},
        {0x09bf0440, 2624, "ed4e9ea7270e09b9516dd4d8ae9674149d6aa8a3f495d3386c1d67f6b539846f"},
    }},
    {12, 0, {
        {0x09b7a380, 448, "63b710beeaa0717a5830dee6f717b3fd2c898c06dcd76747fb237bdc982afb46"},
        {0x09bf0e80, 2752, "d19201fd8359f524cda83fa183dfab416f37c4602ee440b63070a3d4192ff520"},
    }},
    {13, TILE1_DMA, {
        {0x09b7a540, 832, "c112b2e20ca6b2b0434a378f7ecb1f76e1d19f51da838e9e5c1c4c5193316a3e"},
        {0x09bf1940, 2624, "9bc68b156aa9070e67cbc008bf34c63a7d69e74f109c10b323ffcdcd5112b306"},
    }},
    {14, 0, {
        {0x09b7a880, 448, "63b710beeaa0717a5830dee6f717b3fd2c898c06dcd76747fb237bdc982afb46"},
        {0x09bf2380, 2752, "6f35693f98618f9d4cefc5b6a16d610ef8ac3269b6378918c5be442afe8c8240"},
    }},
    {20, 0, {
        {0x09bbc580, 704, "11883d73734519fea563225899ad923788c38e7b517dd4aa58b4b1809818f941"},
        {0x09bf7bc0, 3200, "24d3d803642bbc0878c57c2fdc48d8b51b01f21c2da16f9f7303b562bf19bcef"},
    }},
};

static const uint32_t gpu_tiles[] = { TILE0_DMA, TILE1_DMA };

#define FRAME (6400u * 1200)
#define TRACE(...) qemu_log_mask(LOG_UNIMP, "S1_GPU " __VA_ARGS__)
#define OBJECT_BYTES (4u * 1024 * 1024)
#define OBJECT_SNAPSHOTS 256u
#define OBJECT_CACHE_BYTES (16u * 1024 * 1024)
typedef struct {
    bool occupied, valid;
    uint32_t dma, cpu, bytes, width, height, stride;
    uint64_t generations[S1_GPU_OBJECT_CAP];
    uint64_t retired_events[S1_GPU_OBJECT_CAP];
    unsigned retire_sources[S1_GPU_OBJECT_CAP]; /* source slot + 1; zero means none */
    uint8_t *pixels;
    char sha[65];
} S1GPUImage;
typedef struct {
    MemoryRegion io, *high, *low;
    qemu_irq irq;
    S1Pair pair;
    uint32_t dma[2], len[2], pa[2], target, dest;
    uint32_t texture_dma, texture_pa;
    uint8_t *frame, *verify;
    const S1BatchPin *pin;
    uint32_t output;
    unsigned checked_lanes;
    unsigned loaded_lanes; /* This prepare's actual reads; never a pin SHA match. */
    uint8_t tile[2][TILE_BYTES];
    bool tile_valid[2];
    char tile_sha[2][65];
    const uint8_t *verified_snapshot;
    uint32_t verified_dma;
    uint64_t tile_reads, tile_read_bytes;
    unsigned tile_loads[2], span_rows[2];
    uint64_t writes, jobs;
    MC892DMPStats empty_before;
    uint64_t empty_pair;
    bool empty_prepared;
    unsigned logs;
    bool batch21;
    unsigned batch21_jobs, batch21_reads;
    uint64_t batch21_read_bytes;
    const S1BitmapPin *batch21_current;
    S1BitmapWitness bitmap_witnesses[BITMAP_WITNESS_CAP];
    unsigned bitmap_witness_count;
    uint64_t bitmap_sequence, bitmap_reads, bitmap_read_bytes;
    S1BitmapCurrent bitmap_current;
    uint64_t batch21_failed_before, batch21_skipped_before;
    uint32_t command_start[2], command_bytes[2];
    QemuMutex mutex;
    S1GPUObjects objects;
    uint32_t g_low, g_high, g_length, main_slots[2];
    uint8_t g_submit[16], main_w_raw[56], main_desc_raw[2][32];
    uint32_t main_copy_source;
    unsigned main_copy_reads;
    uint64_t object_headers_batch;
    bool main_copy_pending;
    const uint8_t *main_copy_snapshot;
    uint32_t anchors[8], anchor_bytes[8];
    unsigned anchor_count;
    S1GPUImage images[OBJECT_SNAPSHOTS];
    uint32_t cache_bytes;
    S1GPUImage *small;
    bool object_rejected;
    const uint8_t *object_verified;
    S1GPUImage *object_texture;
    unsigned target_jobs;
    unsigned main_target_jobs;
    unsigned diag23_image_denials;
    unsigned diag23_failures;
    bool diag52_capacity;
    unsigned diag70_image_denials;
    unsigned diag71_target_denials;
    unsigned diag28_logs;
    unsigned diag40_records, diag40_denials;
    unsigned bitmap_denials;
    unsigned bitmap_candidate_logs;
    unsigned bitmap_alias_logs;
    unsigned diag47_records;
    uint64_t diag47_pairs[8];
    unsigned diag47_jobs[8];
} S1GPU;

/* Effective host banks only: 412 registers, header/path and up to 256 chunks,
 * at most 5360 lines for eight distinct jobs over this device's lifetime.
 * Capture at most 65536 already-owned path bytes; no RAM callbacks.
 * Pre-path exits have no current edge count; cost zero means not computed. */
static void gpu_diag47_unsupported(MC892OSD *s, unsigned job, const char *stage,
                                   const MC892DMPBank *g, const MC892DMPBank *p,
                                   const uint8_t *path, size_t pos, size_t end,
                                   unsigned edges, bool edges_valid,
                                   uint64_t budget, uint64_t cost)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core || !g || !p || !stage || !job || job > 512 ||
        d->diag47_records >= 8) {
        return;
    }
    for (unsigned i = 0; i < d->diag47_records; i++) {
        if (d->diag47_pairs[i] == d->pair.pairs && d->diag47_jobs[i] == job) {
            return;
        }
    }
    unsigned record = d->diag47_records++;
    d->diag47_pairs[record] = d->pair.pairs;
    d->diag47_jobs[record] = job;
    bool path_valid = path && pos <= end;
    size_t bytes = path_valid ? end - pos : 0;
    size_t captured = bytes < 65536 ? bytes : 65536;
    size_t chunks = (captured + 255) / 256;
    char hex[513];
    static const char digits[] = "0123456789abcdef";
    TRACE("diag48 record=%u pair=%" PRIu64 " job=%u stage=%s result=unsupported "
          "edge_count=%u edge_count_valid=%u raster_budget=%" PRIu64
          " cost=%" PRIu64 " cost_known=%u gradient_next=%u gradient_upload=%u "
          "semantics=effective_bank registers=412 max_registers=512 max_records=8 "
          "max_lines=5360 max_path_bytes=65536 chunk_bytes=256\n",
          record + 1, d->pair.pairs + 1, job, stage, edges, edges_valid,
          budget, cost, cost != 0, p->gradient_next, p->gradient_upload);
    TRACE("diag48_path record=%u pos=%zu end=%zu valid=%u bytes=%zu "
          "captured=%zu truncated=%u chunks=%zu max_bytes=65536 chunk_bytes=256\n",
          record + 1, pos, end, path_valid, bytes, captured, bytes > captured, chunks);
    for (size_t offset = 0; offset < captured; offset += 256) {
        size_t count = captured - offset < 256 ? captured - offset : 256;
        for (size_t i = 0; i < count; i++) {
            uint8_t value = path[pos + offset + i];
            hex[2 * i] = digits[value >> 4];
            hex[2 * i + 1] = digits[value & 15];
        }
        hex[2 * count] = 0;
        TRACE("diag48_path_chunk record=%u offset=%zu bytes=%zu hex=%s\n",
              record + 1, pos + offset, count, hex);
    }
    for (unsigned bank = 0; bank < 2; bank++) {
        const MC892DMPBank *b = bank ? p : g;
        unsigned first = bank ? 0xa0 : 0;
        unsigned limit = bank ? 0x1b6 : 0x86;
        for (unsigned reg = first; reg < limit; reg++) {
            TRACE("diag48_reg record=%u bank=%c reg=%03x value=%08x "
                  "written=%u known=%x\n",
                  record + 1, bank ? 'p' : 'g', reg, b->words[reg],
                  b->written[reg], b->known_lanes[reg]);
        }
    }
}

/* GPU028 observes existing decisions and host counters only. At most 128
 * records per device, including failures; no guest reads or revalidation.
 * gpu_prepare resets both target counters to zero, so their values are also
 * the per-pair target-count deltas after a successful prepare. */
static void gpu_diag28_pair(const MC892OSD *c, const char *gate, unsigned reason,
                            uint64_t jobs, const MC892DMPStats *before)
{
    if (!c) return;
    S1GPU *d = c->opaque;
    if (!d || d->diag28_logs >= 128) return;
    const MC892DMPStats *s = &c->dmp_stats;
    if (!before) before = s;
    d->diag28_logs++;
    TRACE("diag28 record=%u max_records=128 pair=%" PRIu64 " gate=%s guard=%u "
          "jobs=%" PRIu64 " completed_delta=%" PRIu64 " rendered_delta=%" PRIu64
          " empty_jobs=%" PRIu64 " pixel_delta=%" PRIu64
          " completed=%" PRIu64 " rendered=%" PRIu64 " empty=%" PRIu64
          " pixels=%" PRIu64 " rejected=%" PRIu64 " failed=%" PRIu64
          " skipped=%" PRIu64 " prepared=%u empty_pair=%" PRIu64
          " target_deltas_valid=%u target_jobs_delta=%u main_target_jobs_delta=%u"
          " target_jobs=%u main_target_jobs=%u target=%08x dest=%08x "
          "empty_callback_called=%u "
          "locked=%u fresh=%u,%u ready=%u pending=%u irq=%u done=%u fault=%u\n",
          d->diag28_logs, d->pair.pairs + 1, gate, reason, jobs,
          s->completed_jobs - before->completed_jobs,
          s->rendered_jobs - before->rendered_jobs,
          s->empty_band_jobs - before->empty_band_jobs,
          s->pixels_written - before->pixels_written,
          s->completed_jobs, s->rendered_jobs, s->empty_band_jobs, s->pixels_written,
          s->rejected_batches, s->failed_jobs, s->skipped_primitives,
          d->empty_prepared, d->empty_pair,
          d->empty_prepared && d->empty_pair == d->pair.pairs,
          d->target_jobs, d->main_target_jobs,
          d->target_jobs, d->main_target_jobs, d->target, d->dest,
          !strcmp(gate, "empty_route") && (reason == 0 || reason == 4),
          d->pair.locked, d->pair.fresh[0], d->pair.fresh[1],
          c->dmp_ready, c->pending, c->active_irq,
          !!(c->regs[0x58 / 4] & DONE_BIT), d->pair.fault);
}

/* A single board instance. Published before vCPUs start; no host event API. */
static S1GPU *gpu_natural_device;
static void gpu_images_event(S1GPU *d, const S1GPUObjectObservation *e);

QEMU_PLUGIN_EXPORT void s1_gpu_natural_event(unsigned event)
{
    S1GPU *d = gpu_natural_device;
    if (!d || !current_cpu) {
        return;
    }
    qemu_mutex_lock(&d->mutex);
    unsigned before = d->objects.event_count;
    s1_gpu_objects_event(&d->objects, current_cpu, d->high, d->low, event);
    gpu_images_event(d, d->objects.event_count > before ? &d->objects.events[before] : NULL);
    if (d->objects.event_count > before) {
        const S1GPUObjectObservation *e = &d->objects.events[before];
        TRACE("object event=%u seq=%u cpu=%d pc=%08x diagnostic_pc=%08x "
              "address=%08x generation=%" PRIu64 " reason=%u live=%u\n",
              event, before + 1, e->cpu_index, e->fixed_pc, e->diagnostic_pc,
              e->address, e->generation, e->reason, d->objects.live_count);
    }
    qemu_mutex_unlock(&d->mutex);
}

/* Observe only host snapshots already read by dmp_submit. No RAM callbacks. */
static bool gpu_diag21_pair(MC892OSD *s, const uint8_t *g, size_t gn,
                            const uint8_t *p, size_t pn)
{
    S1GPU *d = s->opaque;
    if (!d || s != &d->pair.core || s->dmp_memory.opaque != d ||
        !current_cpu || current_cpu->cpu_index != 2 || d->pair.pairs != 20 ||
        d->dma[0] != 0x09bbc840 || d->len[0] != 9600 ||
        d->dma[1] != 0x09bf8840 || d->len[1] != 15680 ||
        s->dmp_lists[0].address != d->dma[0] ||
        s->dmp_lists[1].address != d->dma[1] ||
        (uint64_t)s->dmp_lists[0].pairs * 8 != gn ||
        (uint64_t)s->dmp_lists[1].pairs * 8 != pn ||
        gn != d->len[0] || pn != d->len[1]) {
        return false;
    }
    g_autofree char *gh = g_compute_checksum_for_data(G_CHECKSUM_SHA256, g, gn);
    g_autofree char *ph = g_compute_checksum_for_data(G_CHECKSUM_SHA256, p, pn);
    bool match = !strcmp(gh, "4481bae191eb0772f5ba07301f76ddbd25a5b17a2d6dd524bb36a3fcee8a5b9d") &&
                 !strcmp(ph, "2facd34c708356a22951a97005ad30dff37725fe5dcd09c66d59d83fdac25188");
    /* The exact pair21 lane hashes are the lane identity check for the
     * first not-yet-pinned batch. Promote them only after both hashes match. */
    if (match) d->checked_lanes = 3;
    TRACE("diag21 identity=%s pair=21 lane0=09bbc840/9600/%s "
          "lane1=09bf8840/15680/%s max_records=64\n",
          match ? "match" : "mismatch", gh, ph);
    return match;
}

static void gpu_diag21_job(MC892OSD *s, unsigned job, const MC892DMPBank *g,
                           const MC892DMPBank *p, unsigned result)
{
    /* written bits describe the accumulated bank, including inherited fields. */
    unsigned written = (p->written[0x152] ? 1u : 0u) |
                       (p->written[0x155] ? 2u : 0u) |
                       (p->written[0x156] ? 4u : 0u) |
                       (p->written[0x158] ? 8u : 0u);
    TRACE("diag21 pair=21 job=%u result=%u p152=%08x p155=%08x "
          "p156=%08x p158=%08x written=%x p184=%08x p1a3=%08x "
          "p1a4=%08x g085=%08x p1a6=%08x\n",
          job, result, p->words[0x152], p->words[0x155], p->words[0x156],
          p->words[0x158], written, p->words[0x184], p->words[0x1a3],
           p->words[0x1a4], g->words[0x85], p->words[0x1a6]);
}

static void gpu_diag23_job(MC892OSD *s, unsigned job, const MC892DMPBank *g,
                           const MC892DMPBank *p, unsigned result)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core) return;
    if (d->pair.pairs == 40 && job <= 31 && current_cpu && current_cpu->cpu_index == 2) {
        if (d->diag40_records >= 31) return;
        d->diag40_records++;
        TRACE("diag40 job=%u pair=41 result=%u p152=%08x p155=%08x p156=%08x "
              "p158=%08x p184=%08x p1a3=%08x p1a4=%08x p1a6=%08x "
              "g085=%08x p10c=%08x p10d=%08x p10e=%08x p10f=%08x "
              "p110=%08x p111=%08x p112=%08x p113=%08x p114=%08x "
              "G=%08x,%08x,%08x reads=%u bytes=%" PRIu64
              " semantics=effective_bank max_jobs=31\n",
              job, result, p->words[0x152], p->words[0x155], p->words[0x156],
              p->words[0x158], p->words[0x184], p->words[0x1a3], p->words[0x1a4],
              p->words[0x1a6], g->words[0x85], p->words[0x10c], p->words[0x10d],
              p->words[0x10e], p->words[0x10f], p->words[0x110], p->words[0x111],
              p->words[0x112], p->words[0x113], p->words[0x114], d->g_low,
              d->g_high, d->g_length, d->batch21_reads, d->batch21_read_bytes);
        return;
    }
    if (d->pair.pairs != 22 || job > 8) return;
    TRACE("diag23 job=%u result=%u p152=%08x p155=%08x p156=%08x "
          "p158=%08x p184=%08x p1a3=%08x p1a4=%08x g085=%08x "
          "target_written=%u,%u object_rejected=%u denials=%u max_jobs=8\n",
          job, result, p->words[0x152], p->words[0x155], p->words[0x156],
          p->words[0x158], p->words[0x184], p->words[0x1a3], p->words[0x1a4],
          g->words[0x85], !!p->written[0x1a3], !!p->written[0x1a4],
          d->object_rejected, d->diag23_image_denials);
}

static void gpu_diag23_failure(MC892OSD *s, const char *stage,
                               uint32_t address, uint64_t bytes, unsigned row)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core || d->pair.pairs != 22 ||
        d->diag23_failures++) return;
    TRACE("diag23 first-failure stage=%s address=%08x bytes=%" PRIu64
          " row=%u object_rejected=%u max_failures=1\n",
          stage, address, bytes, row, d->object_rejected);
}

/* This profile admits identity-mapped CPU pages only, and requires the
 * resolved region AND its backing offset on every covered page. */
static bool gpu_ram(S1GPU *d, uint64_t a, uint64_t n, bool high)
{
    uint64_t base = high ? 0x80000000 : 0;
    if (!current_cpu || !n || n > FRAME || a < base + 0x02000000 ||
        a > base + 0x16100000 - n) {
        return false;
    }
    for (uint64_t p = a; p < a + n; p = (p | 4095) + 1) {
        hwaddr off, count = MIN(a + n - p, 4096 - (p & 4095)), span = count;
        MemoryRegion *mr = address_space_translate(&address_space_memory, p,
            &off, &span, high, MEMTXATTRS_UNSPECIFIED);
        if (mr != (high ? d->high : d->low) || !memory_region_is_ram(mr) ||
            off != p - base || span < count ||
            cpu_get_phys_page_debug(current_cpu, p & ~4095ULL) != (p & ~4095ULL)) {
            TRACE("map denied at %08" PRIx64 "\n", p);
            return false;
        }
    }
    return true;
}

static bool gpu_read_ram(uint32_t pa, void *dst, size_t n)
{
    return address_space_read(&address_space_memory, pa, MEMTXATTRS_UNSPECIFIED,
                              dst, n) == MEMTX_OK;
}

static bool gpu_object(S1GPU *d, uint32_t a, void *dst, size_t n)
{
    return !(a & 3) && gpu_ram(d, a, n, false) && gpu_read_ram(a, dst, n);
}

static bool gpu_overlap(uint64_t a, uint64_t n, uint64_t b, uint64_t m)
{
    return a < b + m && b < a + n;
}

/* Metadata provides candidates only. This predicate is shared by selection,
 * ranges, transfers and publication; neither imports nor DMA alone grant RAM. */
static bool gpu_image_span(S1GPU *d, const S1GPUImage *image)
{
    uint64_t a = image->dma, n = image->bytes;
    if (!n || n > OBJECT_BYTES || !image->width || !image->height ||
        image->width > 512 || image->height > 512 ||
        image->stride != image->width * 4 ||
        n != (uint64_t)image->stride * image->height ||
        a < d->g_low || a + n > (uint64_t)d->g_low + d->g_length ||
        image->cpu != (uint64_t)d->g_high + a - d->g_low ||
        !gpu_ram(d, a, n, false) || !gpu_ram(d, image->cpu, n, true)) {
        return false;
    }
    for (unsigned i = 0; i < 2; i++) {
        if (gpu_overlap(a, n, d->main_slots[i], FRAME) ||
            gpu_overlap(a, n, d->command_start[i], d->command_bytes[i]) ||
            gpu_overlap(a, n, gpu_tiles[i], TILE_BYTES)) return false;
    }
    if (gpu_overlap(a, n, d->texture_dma, 3 * 3584)) return false;
    for (unsigned i = 0; i < ARRAY_SIZE(gpu_batch21_bitmaps); i++) {
        const S1BitmapPin *pin = &gpu_batch21_bitmaps[i];
        if (gpu_overlap(a, n, pin->dma, pin->bytes)) return false;
    }
    for (unsigned i = 0; i < d->anchor_count; i++) {
        uint32_t header = d->anchors[i] & 0x7fffffffu;
        if (gpu_overlap(a, n, header, d->anchor_bytes[i])) return false;
    }
    /* All observed headers remain protected, including retired generations. */
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        unsigned bytes = r->kind == 'W' ? S1_GPU_OBJECT_W_BYTES : S1_GPU_OBJECT_D_BYTES;
        if (gpu_overlap(a, n, r->address & 0x7fffffffu, bytes)) return false;
    }
    return true;
}

static bool gpu_image_aliases(S1GPU *d, S1GPUImage *image, bool capture)
{
    unsigned count = 0;
    if (d->objects.poisoned || !d->objects.submit_count ||
        !gpu_image_span(d, image)) return false;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        const uint8_t *raw = r->submit_raw;
        bool alias = r->kind == 'D' && r->known_live &&
                     ldl_le_p(r->raw + 8) == image->dma;
        if (capture) {
            image->generations[i] = image->retired_events[i] = 0;
            image->retire_sources[i] = 0;
        } else if (image->retired_events[i]) {
            /* The original generation stays recorded. A reused slot cannot
             * inherit its permission, even for identical bytes and layout. */
            if (!image->generations[i] || (r->known_live &&
                gpu_overlap(image->dma, image->bytes, ldl_le_p(r->raw + 8),
                            ldl_le_p(r->raw + 12)))) return false;
            continue;
        }
        if (r->kind == 'D' && r->known_live && !alias &&
            gpu_overlap(image->dma, image->bytes, ldl_le_p(r->raw + 8),
                        ldl_le_p(r->raw + 12))) return false;
        if (alias) {
            /* D+0 allocation may be zero. No D+20 parent interpretation. */
            if (!r->header_valid || !r->submit_valid || r->pending_rebind ||
                ldl_le_p(raw + 4) != image->cpu ||
                ldl_le_p(raw + 8) != image->dma ||
                ldl_le_p(raw + 12) != image->bytes ||
                ldl_le_p(raw + 16) != image->stride ||
                memcmp(raw, r->raw, S1_GPU_OBJECT_D_BYTES)) return false;
            if (capture) image->generations[i] = r->generation;
            else if (image->generations[i] != r->generation) return false;
            count++;
        } else if (!capture && image->generations[i]) {
            return false;
        }
    }
    return count != 0;
}

static bool gpu_image_record_layout(const S1GPUImage *image,
                                    const S1GPUObjectRecord *r)
{
    return r->kind == 'D' && r->known_live && r->header_valid &&
           r->submit_valid && !r->pending_rebind &&
           ldl_le_p(r->raw + 4) == image->cpu &&
           ldl_le_p(r->raw + 8) == image->dma &&
           ldl_le_p(r->raw + 12) == image->bytes &&
           ldl_le_p(r->raw + 16) == image->stride &&
           !memcmp(r->raw, r->submit_raw, S1_GPU_OBJECT_D_BYTES);
}

/* Preserve only a proved view-only release. Never change a saved generation,
 * add a replacement witness, or revive an invalid image. The source is another
 * original, active witness and cannot itself later be retired. */
static bool gpu_image_retire_view(S1GPU *d, S1GPUImage *image, unsigned slot,
                                  const S1GPUObjectObservation *e)
{
    const S1GPUObjectRecord *r = &d->objects.objects[slot];
    if (!e || e->event != S1_GPU_OBJECT_D_RELEASE ||
        e->reason != S1_GPU_OBJECT_RELEASED || !e->code_valid ||
        !e->header_valid || !e->release_preserves_storage ||
        e->address != r->address || e->previous_generation != image->generations[slot] ||
        r->generation != e->previous_generation || r->known_live ||
        r->invalidated_event != d->objects.event_count ||
        r->event != S1_GPU_OBJECT_D_DERIVED || !r->source_known_live ||
        r->source_offset_r6 || memcmp(e->raw, r->raw, S1_GPU_OBJECT_D_BYTES)) return false;
    unsigned source_slot = S1_GPU_OBJECT_CAP, active = 0;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        if (image->retire_sources[i] == slot + 1) return false;
        if (i == slot || !image->generations[i] || image->retired_events[i]) continue;
        const S1GPUObjectRecord *source = &d->objects.objects[i];
        if (image->generations[i] != source->generation ||
            !gpu_image_record_layout(image, source)) return false;
        active++;
        if (source->address == r->source_r5 &&
            source->generation == r->source_generation) source_slot = i;
    }
    if (!active || source_slot == S1_GPU_OBJECT_CAP) return false;
    const S1GPUObjectRecord *source = &d->objects.objects[source_slot];
    uint8_t raw[S1_GPU_OBJECT_D_BYTES];
    if (!s1_gpu_objects_read(&d->objects, current_cpu, d->high, d->low,
                             source->address, raw, sizeof raw, false) ||
        memcmp(raw, source->raw, sizeof raw)) return false;
    image->retired_events[slot] = d->objects.event_count;
    image->retire_sources[slot] = source_slot + 1;
    TRACE("object view-retired dma=%08x slot=%u generation=%" PRIu64
          " event=%u source_slot=%u source_generation=%" PRIu64 " active=%u\n",
          image->dma, slot, image->generations[slot], d->objects.event_count,
          source_slot, image->generations[source_slot], active);
    return true;
}

/* Exact resource layout only; the D record does not establish allocation
 * ownership. Invalid evidence with this layout must fail, never disappear
 * from the set merely because its header/submit validity changed. */
static bool gpu_bitmap_alias_layout(S1GPU *d, const S1GPUObjectRecord *r,
                                    uint32_t dma, uint32_t bytes, uint32_t p152)
{
    /* QEMU ldl_le_p returns int; decode uint32_t before 64-bit widening. */
    return r->kind == 'D' && r->known_live &&
           (uint32_t)ldl_le_p(r->raw + 4) == (uint64_t)d->g_high + dma - d->g_low &&
           ldl_le_p(r->raw + 8) == dma &&
           ldl_le_p(r->raw + 12) == bytes &&
           ldl_le_p(r->raw + 16) == (p152 >> 16) * 4;
}

/* Slot order is canonical. Compare the complete current set, not a subset;
 * stage capture locally and publish only after every live header was read.
 * Event checks use metadata only and never spend the live-reader budget. */
static bool gpu_bitmap_alias_set(S1GPU *d, uint32_t dma, uint32_t bytes,
                                 uint32_t p152, S1BitmapAliasSet *saved,
                                 bool capture, bool read_live, unsigned *matches)
{
    S1BitmapAliasSet next = {0};
    if (matches) *matches = 0;
    if (d->objects.poisoned || !d->objects.submit_count ||
        (read_live && !current_cpu) ||
        (!capture && (!saved->valid || !saved->count ||
                       saved->count > BITMAP_ALIAS_CAP))) return false;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        if (!gpu_bitmap_alias_layout(d, r, dma, bytes, p152)) continue;
        if (matches) (*matches)++;
        if (next.count >= BITMAP_ALIAS_CAP || !r->header_valid ||
            !r->submit_valid || r->pending_rebind ||
            memcmp(r->raw, r->submit_raw, S1_GPU_OBJECT_D_BYTES)) return false;
        S1BitmapAlias *member = &next.members[next.count];
        member->slot = i;
        member->generation = r->generation;
        memcpy(member->raw, r->raw, sizeof member->raw);
        memcpy(member->submit_raw, r->submit_raw, sizeof member->submit_raw);
        if (!capture) {
            if (next.count >= saved->count) return false;
            const S1BitmapAlias *original = &saved->members[next.count];
            if (member->slot != original->slot ||
                member->generation != original->generation ||
                memcmp(member->raw, original->raw, sizeof member->raw) ||
                memcmp(member->submit_raw, original->submit_raw,
                       sizeof member->submit_raw)) return false;
        }
        if (read_live) {
            uint8_t live[S1_GPU_OBJECT_D_BYTES];
            if (!s1_gpu_objects_read(&d->objects, current_cpu, d->high, d->low,
                                     r->address, live, sizeof live, false) ||
                memcmp(live, member->raw, sizeof live) ||
                memcmp(live, member->submit_raw, sizeof live)) return false;
        }
        next.count++;
    }
    if (!next.count || (!capture && next.count != saved->count) ||
        d->objects.poisoned) return false;
    if (capture) {
        next.valid = true;
        *saved = next;
    }
    return true;
}

static void gpu_images_event(S1GPU *d, const S1GPUObjectObservation *e)
{
    /* D object events are not bitmap allocation/free events. Bitmap witnesses
     * are content hints only; each natural draw lease revalidates G and rereads
     * the requested bytes before accepting them. */
    for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
        S1BitmapWitness *w = &d->bitmap_witnesses[i];
        if (!w->valid || !w->aliases.valid) continue;
        if (!gpu_bitmap_alias_set(d, w->dma, w->bytes, w->p152,
                                  &w->aliases, false, false, NULL)) w->valid = false;
    }
    for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) {
        S1GPUImage *image = &d->images[i];
        for (unsigned j = 0; image->valid && j < d->objects.object_count; j++) {
            const S1GPUObjectRecord *r = &d->objects.objects[j];
            if (image->generations[j] && !image->retired_events[j]) {
                if ((!r->known_live || r->generation != image->generations[j]) &&
                    !gpu_image_retire_view(d, image, j, e)) image->valid = false;
            } else if (r->kind == 'D' && r->header_valid &&
                       (r->known_live || (e && e->address == r->address)) &&
                       (!image->retired_events[j] ||
                        r->generation != image->generations[j] ||
                        (e && e->address == r->address &&
                         image->retired_events[j] != d->objects.event_count)) &&
                       gpu_overlap(image->dma, image->bytes, ldl_le_p(r->raw + 8),
                                   ldl_le_p(r->raw + 12))) {
                image->valid = false;
            }
        }
        if (d->objects.poisoned) image->valid = false;
    }
    /* A later image's source read may exhaust the shared lifetime budget.
     * Retirements processed earlier in this call must fail closed as well. */
    if (d->objects.poisoned) {
        for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) d->images[i].valid = false;
    }
}

static S1GPUImage *gpu_image_find(S1GPU *d, uint64_t a, uint64_t n)
{
    for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) {
        S1GPUImage *image = &d->images[i];
        if (image->occupied && gpu_overlap(a, n, image->dma, image->bytes)) {
            return image;
        }
    }
    return NULL;
}

static bool gpu_image_texture(S1GPU *d, uint64_t a, uint64_t n)
{
    S1GPUImage *image = gpu_image_find(d, a, n);
    return !d->pin && !d->batch21 && image && image != d->small && image->valid &&
           a == image->dma && n == image->bytes &&
           gpu_image_aliases(d, image, false);
}

/* One rejected batch23 image range, using only already captured host metadata.
 * No new guest reads, generation changes, or authorization decisions. */
static void gpu_diag23_image_denied(S1GPU *d, S1GPUImage *image,
                                    uint64_t a, uint64_t n)
{
    if (d->pair.pairs != 22 || d->diag23_image_denials++) return;
    TRACE("diag23 image-denied dma=%08" PRIx64 " n=%" PRIu64
          " image=%08x/%u valid=%u small=%u pin=%u batch21=%u "
          "poisoned=%u submit=%" PRIu64 " events=%u sha=%s max_aliases=%u\n",
          a, n, image->dma, image->bytes, image->valid, image == d->small,
          d->pin != NULL, d->batch21, d->objects.poisoned,
          d->objects.submit_count, d->objects.event_count, image->sha,
          S1_GPU_OBJECT_CAP);
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        if (!image->generations[i] && !(r->kind == 'D' &&
            gpu_overlap(image->dma, image->bytes, ldl_le_p(r->raw + 8),
                        ldl_le_p(r->raw + 12)))) continue;
        TRACE("diag23 alias slot=%u address=%08x saved=%" PRIu64
              " current=%" PRIu64 " live=%u pending=%u header=%u submit=%u "
              "event=%u invalidated=%" PRIu64 "/%u "
              "raw=%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x "
              "submitted=%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x\n",
              i, r->address, image->generations[i], r->generation,
              r->known_live, r->pending_rebind, r->header_valid, r->submit_valid,
              r->event, r->invalidated_event, r->invalidated_reason,
              ldl_le_p(r->raw), ldl_le_p(r->raw + 4), ldl_le_p(r->raw + 8),
              ldl_le_p(r->raw + 12), ldl_le_p(r->raw + 16), ldl_le_p(r->raw + 20),
              ldl_le_p(r->raw + 24), ldl_le_p(r->raw + 28),
              ldl_le_p(r->raw + 32), ldl_le_p(r->raw + 36),
              ldl_le_p(r->submit_raw), ldl_le_p(r->submit_raw + 4),
              ldl_le_p(r->submit_raw + 8), ldl_le_p(r->submit_raw + 12),
              ldl_le_p(r->submit_raw + 16), ldl_le_p(r->submit_raw + 20),
              ldl_le_p(r->submit_raw + 24), ldl_le_p(r->submit_raw + 28),
              ldl_le_p(r->submit_raw + 32), ldl_le_p(r->submit_raw + 36));
    }
}

/* Charge final identity reads to the same lifetime budget as lifecycle reads.
 * This never refreshes a generation or repairs an invalidated record. */
static bool gpu_image_live_headers(S1GPU *d, S1GPUImage *image)
{
    uint8_t raw[S1_GPU_OBJECT_D_BYTES];
    if (!gpu_image_aliases(d, image, false) ||
        !s1_gpu_objects_read(&d->objects, current_cpu, d->high, d->low,
                             0x026e963c, raw, sizeof d->g_submit, false) ||
        memcmp(raw, d->g_submit, sizeof d->g_submit)) return false;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        if (!image->generations[i] || image->retired_events[i]) continue;
        S1GPUObjectRecord *r = &d->objects.objects[i];
        if (!s1_gpu_objects_read(&d->objects, current_cpu, d->high, d->low,
                                 r->address, raw, sizeof raw, false) ||
            memcmp(raw, r->submit_raw, sizeof raw)) return false;
    }
    return gpu_image_aliases(d, image, false);
}

/* Diagnostic only: classify candidate-layout/alias rejection using bounded
 * already-captured metadata; never reads guest RAM or grants target access. */
static void gpu_diag71_target_denial(S1GPU *d, const S1GPUImage *candidate)
{
    if (!d || !candidate || d->diag71_target_denials >= 4) return;
    unsigned aliases = 0, malformed = 0, conflicts = 0;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        bool alias = r->kind == 'D' && r->known_live &&
                     ldl_le_p(r->raw + 8) == candidate->dma;
        bool overlap = r->kind == 'D' && r->known_live &&
            gpu_overlap(candidate->dma, candidate->bytes, ldl_le_p(r->raw + 8),
                        ldl_le_p(r->raw + 12));
        if (alias) {
            aliases++;
            if (!r->header_valid || !r->submit_valid || r->pending_rebind ||
                ldl_le_p(r->raw + 4) != candidate->cpu ||
                ldl_le_p(r->raw + 12) != candidate->bytes ||
                ldl_le_p(r->raw + 16) != candidate->stride ||
                memcmp(r->raw, r->submit_raw, S1_GPU_OBJECT_D_BYTES)) malformed++;
        } else if (overlap) conflicts++;
    }
    bool span = gpu_image_span(d, candidate);
    d->diag71_target_denials++;
    TRACE("diag71 target-denied record=%u dma=%08x cpu=%08x bytes=%u layout=%ux%u/%u "
          "span=%u aliases=%u malformed=%u conflicts=%u object_count=%u poisoned=%u "
          "poison_reason=%u read_bytes=%" PRIu64 "/%u live=%u submit=%" PRIu64
          " events=%u cache=%u/%u small=%08x target_jobs=%u\n",
          d->diag71_target_denials,candidate->dma,candidate->cpu,candidate->bytes,
          candidate->width,candidate->height,candidate->stride,span,aliases,malformed,
          conflicts,d->objects.object_count,d->objects.poisoned,d->objects.poison_reason,
          d->objects.bytes_read,S1_GPU_OBJECT_BYTE_CAP,d->objects.live_count,
          d->objects.submit_count,d->objects.event_count,d->cache_bytes,
          OBJECT_CACHE_BYTES,d->small?d->small->dma:0,d->target_jobs);
}

/* Preserve the full same-batch live-header snapshot and its cumulative byte
 * cap, but defer it until a real object target/texture is about to be used. */
static bool gpu_refresh_object_headers(S1GPU *d)
{
    if (!d || !current_cpu) return false;
    uint64_t batch = d->pair.pairs + 1;
    if (d->object_headers_batch == batch) return !d->objects.poisoned;
    d->object_headers_batch = batch;
    s1_gpu_objects_submit(&d->objects, current_cpu, d->high, d->low);
    return !d->objects.poisoned;
}

static bool gpu_object_target(MC892OSD *s, uint32_t dma, unsigned width,
                              unsigned height, unsigned stride)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core || s->dmp_memory.opaque != d) return false;
    d->target_jobs++;
    if (dma != d->target && (!d->output || dma != d->output))
        gpu_refresh_object_headers(d);
    if (d->small) {
        if (dma != d->small->dma || width != d->small->width ||
            height != d->small->height || stride != d->small->stride ||
            !gpu_image_aliases(d, d->small, false)) d->object_rejected = true;
        return !d->object_rejected;
    }
    if (dma == d->target || (d->output && dma == d->output)) {
        unsigned expected_width = d->output ? 80 : 1600;
        unsigned expected_height = d->output ? 48 : 1200;
        if (dma != (d->output ? d->output : d->target) ||
            width != expected_width || height != expected_height ||
            stride != expected_width * 4) d->object_rejected = true;
        if (!d->output && !d->object_rejected) d->main_target_jobs++;
        return !d->object_rejected;
    }
    /* A fixed pinned batch cannot opt into the general object path. */
    if (d->pin || d->batch21 || d->target_jobs != 1 || !width || !height ||
        width > 512 || height > 512 || stride != width * 4 ||
        (uint64_t)stride * height > OBJECT_BYTES) {
        d->object_rejected = true;
        return false;
    }
    S1GPUImage candidate = {
        .dma = dma, .cpu = d->g_high + (uint64_t)dma - d->g_low,
        .bytes = stride * height, .width = width, .height = height, .stride = stride,
    };
    if (!gpu_image_aliases(d, &candidate, true)) {
        gpu_diag71_target_denial(d, &candidate);
        d->object_rejected = true;
        return false;
    }
    S1GPUImage *image = gpu_image_find(d, dma, candidate.bytes);
    if (image && (image->dma != dma || image->bytes != candidate.bytes)) {
        d->object_rejected = true;
        return false;
    }
    if (!image) {
        for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) {
            if (!d->images[i].occupied) {
                image = &d->images[i];
                break;
            }
        }
    }
    if (!image || (!image->occupied &&
        candidate.bytes > OBJECT_CACHE_BYTES - d->cache_bytes)) {
        if (!d->diag52_capacity) {
            d->diag52_capacity = true;
            unsigned occupied = 0;
            for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) occupied += d->images[i].occupied;
            TRACE("diag52 capacity dma=%08x bytes=%u occupied=%u cap=%u cache=%u cache_cap=%u slot_missing=%u\n",
                  dma, candidate.bytes, occupied, OBJECT_SNAPSHOTS, d->cache_bytes,
                  OBJECT_CACHE_BYTES, image == NULL);
        }
        d->object_rejected = true;
        return false;
    }
    uint8_t *pixels = image->pixels;
    if (!pixels) {
        pixels = g_malloc(candidate.bytes);
        d->cache_bytes += candidate.bytes;
    }
    *image = candidate;
    image->occupied = true;
    image->pixels = pixels;
    d->small = image;
    if (!gpu_read_ram(image->cpu, d->frame, image->bytes)) {
        d->object_rejected = true;
        return false;
    }
    g_autofree char *sha = g_compute_checksum_for_data(G_CHECKSUM_SHA256,
                                                       d->frame, image->bytes);
    TRACE("object target batch=%" PRIu64 " dma=%08x cpu=%08x layout=%ux%u/%u "
          "bytes=%u submit=%" PRIu64 " before=%s\n", d->pair.pairs + 1,
          dma, image->cpu, width, height, stride, image->bytes,
          d->objects.submit_count, sha);
    return true;
}

static int gpu_object_rgba(MC892OSD *s, uint32_t dma, const uint8_t *snapshot,
                           size_t bytes, unsigned storage_width,
                           unsigned storage_height, unsigned stride,
                           unsigned sample_width, unsigned sample_height,
                           uint32_t target_dma)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core || s->dmp_memory.opaque != d) return -1;
    if (d->main_copy_snapshot == snapshot && snapshot && dma == d->main_copy_source &&
        bytes == FRAME && storage_width == 1600 && storage_height == 1200 &&
        stride == 6400 && sample_width == 1600 && sample_height == 1200 &&
        target_dma == d->target && !d->main_copy_pending) {
        d->main_copy_snapshot = NULL;
        TRACE("main-copy-fastpath-authorized batch=%" PRIu64 " source=%08x target=%08x bytes=%zu\n",
              d->pair.pairs + 1, dma, target_dma, bytes);
        return 2;
    }
    S1GPUImage *image = gpu_image_find(d, dma, bytes);
    if (!image) return 0; /* Retail bitmaps are never promoted by imports. */
    if (!snapshot || d->object_verified != snapshot || d->object_texture != image ||
        !gpu_image_texture(d, dma, bytes) || image->width != storage_width ||
        image->height != storage_height || image->stride != stride ||
        !sample_width || !sample_height || sample_width > storage_width ||
        sample_height > storage_height ||
        target_dma != (d->small ? d->small->dma : d->target) ||
        memcmp(snapshot, image->pixels, bytes)) return -1;
    d->object_verified = NULL;
    d->object_texture = NULL;
    TRACE("object rgba batch=%" PRIu64 " dma=%08x bytes=%zu layout=%ux%u/%u sha=%s\n",
          d->pair.pairs + 1, dma, bytes, storage_width, storage_height, stride, image->sha);
    return 1;
}

#define CHECK(c) do { if (!(c)) { TRACE("guard line=%d\n", __LINE__); return false; } } while (0)
static bool gpu_prepare(S1GPU *d)
{
    /* Pinned boot build. Read live G, surface, binding, W and producer.
     * These are validation anchors, never a fallback for missing commands. */
    uint8_t g[16], s[112], b[24], w[56], desc[32], derived[32], prod[96];
    uint32_t slots[2];
    MC892OSD *c = &d->pair.core;
    d->empty_prepared = false;
    d->small = NULL;
    d->object_rejected = false;
    d->object_verified = NULL;
    d->object_texture = NULL;
    d->target_jobs = 0;
    d->main_target_jobs = 0;
    CHECK(gpu_object(d, 0x026e963c, g, sizeof g));
    uint64_t low = (uint32_t)ldl_le_p(g + 4), high = (uint32_t)ldl_le_p(g + 8), length = (uint32_t)ldl_le_p(g + 12);
    TRACE("G low=%08" PRIx64 " high=%08" PRIx64 " length=%08" PRIx64 "\n", low, high, length);
    CHECK(low >= 0x02000000 && low + length <= 0x16100000 && high >= 0x82000000 &&
          high + length <= 0x96100000);
    d->g_low = low;
    d->g_high = high;
    d->g_length = length;
    memcpy(d->g_submit, g, sizeof g);
    for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
        S1BitmapWitness *witness = &d->bitmap_witnesses[i];
        if (witness->valid && (witness->g_low != low || witness->g_high != high ||
                               witness->g_length != length)) {
            TRACE("bitmap witness-invalid seq=%" PRIu64 " reason=g_window_changed\n",
                  witness->sequence);
            witness->valid = false;
        }
    }
    TRACE("bitmap context G=%08x,%08x,%08x witnesses=%u budget=%u\n",
          d->g_low, d->g_high, d->g_length, d->bitmap_witness_count,
          BITMAP_READ_BUDGET);
    CHECK(gpu_object(d, 0x05c67560, s, sizeof s));
    CHECK(gpu_object(d, (uint32_t)ldl_le_p(s + 108), b, sizeof b));
    CHECK((uint32_t)ldl_le_p(s + 104) == (uint32_t)ldl_le_p(b + 12));
    CHECK(gpu_object(d, (uint32_t)ldl_le_p(b + 12), w, sizeof w));
    memcpy(d->main_w_raw, w, sizeof w);
    CHECK(!memcmp(w, "DWD\0", 4) && lduw_le_p(w + 10) == 1600 &&
          lduw_le_p(w + 12) == 1200 && lduw_le_p(w + 14) == 6400 && !(uint32_t)ldl_le_p(w + 16) &&
          (uint32_t)ldl_le_p(w + 44) == FRAME && lduw_le_p(w + 48) == 1600 &&
          lduw_le_p(w + 50) == 1200 && lduw_le_p(w + 52) == 2 && lduw_le_p(w + 54) < 2);
    CHECK(gpu_object(d, (uint32_t)ldl_le_p(b + 16), derived, sizeof derived));
    d->anchor_count = 6;
    d->anchors[0] = 0x026e963c; d->anchor_bytes[0] = 32;
    d->anchors[1] = 0x05c67560; d->anchor_bytes[1] = sizeof s;
    d->anchors[2] = ldl_le_p(s + 108); d->anchor_bytes[2] = sizeof b;
    d->anchors[3] = ldl_le_p(b + 12); d->anchor_bytes[3] = sizeof w;
    d->anchors[4] = ldl_le_p(b + 16); d->anchor_bytes[4] = S1_GPU_OBJECT_D_BYTES;
    d->anchors[5] = 0x05c67460; d->anchor_bytes[5] = sizeof prod;
    d->target = (uint32_t)ldl_le_p(derived + 8);
    d->dest = (uint32_t)ldl_le_p(derived + 4);
    CHECK((uint32_t)ldl_le_p(derived + 12) == FRAME && (uint32_t)ldl_le_p(derived + 16) == 6400);
    for (unsigned i = 0; i < 2; i++) {
        CHECK(gpu_object(d, (uint32_t)ldl_le_p(w + 24 + i * 4), desc, sizeof desc));
        memcpy(d->main_desc_raw[i], desc, sizeof desc);
        slots[i] = (uint32_t)ldl_le_p(desc);
        d->main_slots[i] = slots[i];
        d->anchors[6 + i] = ldl_le_p(w + 24 + i * 4);
        d->anchor_bytes[6 + i] = S1_GPU_OBJECT_D_BYTES;
        CHECK(slots[i] >= low && slots[i] + (uint64_t)FRAME <= low + length &&
              (uint32_t)ldl_le_p(desc + 8) == slots[i] && (uint32_t)ldl_le_p(desc + 4) == high + slots[i] - low &&
              (uint32_t)ldl_le_p(desc + 12) == FRAME && (uint32_t)ldl_le_p(desc + 16) == 6400);
        CHECK(gpu_ram(d, (uint32_t)ldl_le_p(desc + 4), FRAME, true));
    }
    CHECK(!gpu_overlap(slots[0], FRAME, slots[1], FRAME));
    d->anchor_count = 8;
    CHECK((d->target == slots[0] || d->target == slots[1]) && d->dest == high + d->target - low);
    TRACE("window index=%u slots=%08x,%08x render=%08x pa=%08x bytes=%u\n",
          lduw_le_p(w + 54), slots[0], slots[1], d->target, d->dest, FRAME);
    CHECK(gpu_object(d, 0x05c67460, prod, sizeof prod));
    for (unsigned i = 0; i < 2; i++) {
        uint8_t *lane = prod + (i ? 0x30 : 4);
        uint64_t start = (uint32_t)ldl_le_p(lane + 4), va = (uint32_t)ldl_le_p(lane + 8);
        uint64_t a = c->regs[(0x10d4 + i * 16) / 4];
        uint64_t n = 8ULL * c->regs[(0x10dc + i * 16) / 4];
        TRACE("lane=%u dma=%08" PRIx64 " n=%" PRIu64 " producer=%08" PRIx64 " va=%08" PRIx64 "\n", i, a, n, start, va);
        CHECK(start >= low && start <= a && a + n <= low + length && n && n <= 131072 &&
              va == high + start - low && a - start + n == 4ULL * (uint32_t)ldl_le_p(lane + 16));
        CHECK(!gpu_overlap(a, n, slots[0], FRAME) && !gpu_overlap(a, n, slots[1], FRAME));
        d->dma[i] = a;
        d->command_start[i] = start;
        d->command_bytes[i] = a + n - start;
        d->len[i] = n;
        d->pa[i] = va + a - start;
        CHECK(gpu_ram(d, d->pa[i], n, true));
    }
    CHECK(d->len[0] + d->len[1] <= 131072 &&
          !gpu_overlap(d->dma[0], d->len[0], d->dma[1], d->len[1]));
    /* 031: three adjacent bitmap reads, relative to live G. */
    d->texture_dma = low + 0x11e6000;
    d->texture_pa = high + 0x11e6000;
    CHECK(length >= 0x11e6000 + 3 * 3584);
    for (unsigned i = 0; i < 2; i++) {
        CHECK(!gpu_overlap(d->texture_dma, 3 * 3584, slots[i], FRAME) &&
              !gpu_overlap(d->texture_dma, 3 * 3584, d->dma[i], d->len[i]));
    }
    d->main_copy_pending = false;
    d->main_copy_source = 0;
    d->main_copy_reads = 0;
    d->main_copy_snapshot = NULL;
    d->writes = c->dmp_stats.pixels_written;
    d->jobs = c->dmp_stats.rendered_jobs;
    d->batch21_failed_before = c->dmp_stats.failed_jobs;
    d->batch21_skipped_before = c->dmp_stats.skipped_primitives;
    d->batch21 = false;
    d->batch21_jobs = d->batch21_reads = 0;
    d->batch21_read_bytes = 0;
    d->batch21_current = NULL;
    memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
    d->bitmap_reads = d->bitmap_read_bytes = 0;
     d->pin = NULL;
    d->checked_lanes = 0;
    d->loaded_lanes = 0;
    d->verified_snapshot = NULL;
    d->verified_dma = 0;
    d->tile_reads = d->tile_read_bytes = 0;
    memset(d->tile_loads, 0, sizeof d->tile_loads);
    memset(d->span_rows, 0, sizeof d->span_rows);
    for (unsigned i = 0; i < ARRAY_SIZE(gpu_pins); i++) {
        if (gpu_pins[i].batch == d->pair.pairs + 1) {
            d->pin = &gpu_pins[i];
            break;
        }
    }
    d->output = d->pin ? d->pin->output : 0;
    if (d->pin) {
        CHECK(current_cpu->cpu_index == 2 && low == 0x08cbe800 &&
              high == 0x88cbe800 && length == 0x01700000 &&
               (d->pin->batch == 20 ? d->target == 0x08cbe800 :
                d->target == 0x09411800) && TILE0_DMA == d->texture_dma + 3 * 3584);
        if (d->pin->batch == 20) {
            g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, prod, sizeof prod);
            CHECK(!strcmp(hash, "7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc"));
        }
    }
    CHECK(!gpu_overlap(TILE0_DMA, TILE_BYTES, TILE1_DMA, TILE_BYTES));
    for (unsigned t = 0; t < ARRAY_SIZE(gpu_tiles); t++) {
        uint32_t dma = gpu_tiles[t];
        CHECK(!gpu_overlap(dma, TILE_BYTES, d->texture_dma, 3 * 3584));
        if (d->pin) {
            CHECK(dma >= low && dma + TILE_BYTES <= low + length &&
                  TILE_PA(dma) == high + dma - low);
        }
        for (unsigned i = 0; i < 2; i++) {
            uint8_t *lane = prod + (i ? 0x30 : 4);
            uint32_t base = ldl_le_p(lane + 4);
            CHECK(!gpu_overlap(dma, TILE_BYTES, slots[i], FRAME) &&
                  !gpu_overlap(dma, TILE_BYTES, base, d->dma[i] - base + d->len[i]));
        }
    }
    if (d->pin) {
        for (unsigned i = 0; i < 2; i++) {
            uint8_t *lane = prod + (i ? 0x30 : 4);
            uint32_t base = ldl_le_p(lane + 4);
            CHECK(base == (i ? 0x09be4800 : 0x09b64800) &&
                  base + 4ULL * (uint32_t)ldl_le_p(lane + 12) == d->dma[i] &&
                  d->dma[i] == d->pin->lane[i].dma && d->len[i] == d->pin->lane[i].len);
        }
    }
    if (d->output) {
        unsigned t = d->output == TILE1_DMA;
        CHECK(d->output == gpu_tiles[t] && !d->tile_valid[t] &&
              gpu_ram(d, d->output, TILE_BYTES, false) &&
              gpu_ram(d, TILE_PA(d->output), TILE_BYTES, true));
        /* Keep raster scratch separate from both published snapshots. */
        CHECK(gpu_read_ram(TILE_PA(d->output), d->frame, TILE_BYTES));
        g_autofree char *before = g_compute_checksum_for_data(G_CHECKSUM_SHA256, d->frame, TILE_BYTES);
        TRACE("offscreen before=%s\n", before);
        return true;
    }
    if (d->pin && d->pin->batch == 20) {
        {
            for (unsigned row = 0; row < 48; row++) {
                unsigned y = 1137u + row;
                unsigned x = 924u;
                size_t n = 320u;
                uint64_t offset = (1199u - y) * 6400u + x * 4u;
                if (!gpu_ram(d, d->target + offset, n, false) ||
                    !gpu_ram(d, d->dest + offset, n, true) ||
                    !gpu_read_ram(d->dest + offset, d->frame + offset, n)) {
                    return false;
                }
            }
        }
        GChecksum *before = g_checksum_new(G_CHECKSUM_SHA256);
        {
            for (unsigned row = 0; row < 48; row++) {
                unsigned y = 1137u + row;
                unsigned x = 924u;
                size_t n = 320u;
                uint64_t offset = (1199u - y) * 6400u + x * 4u;
                g_checksum_update(before, d->frame + offset, n);
            }
        }
        TRACE("before-spans=%s bytes=15360\n", g_checksum_get_string(before));
        g_checksum_free(before);
        return true;
    } else {
        CHECK(gpu_read_ram(d->dest, d->frame, FRAME));
    }
    g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, d->frame, FRAME);
    TRACE("before=%s\n", hash);
    d->empty_before = c->dmp_stats;
    d->empty_pair = d->pair.pairs;
    d->empty_prepared = true;
    return true;
}
#undef CHECK

static bool gpu_pixel(S1GPU *d, uint64_t a, uint64_t n)
{
    if (d->object_rejected) return false;
    if (d->small) {
        S1GPUImage *image = d->small;
        return n && n <= image->stride && a >= image->dma &&
               a - image->dma <= image->bytes - n &&
               (a - image->dma) % image->stride + n <= image->stride &&
               gpu_image_aliases(d, image, false);
    }
    if (d->pin && d->pin->batch == 20) {
        if (d->checked_lanes != 3 || !d->tile_reads || d->tile_reads > 2 ||
            d->verified_snapshot) {
            return false;
        }
        unsigned tile = d->tile_reads - 1;
        unsigned row = d->span_rows[tile];
        if (row >= 48) {
            return false;
        }
        uint64_t y = 1137u + row;
        uint64_t address = (uint64_t)d->target + (1199u - y) * 6400u +
                           924u * 4u;
        size_t bytes = 320u;
        if (a != address || n != bytes) {
            TRACE("batch20 span reject tile=%u row=%u got=%08" PRIx64 "/%" PRIu64
                  " expected=%08" PRIx64 "/%zu\n", tile, row, a, n, address, bytes);
            return false;
        }
        return true;
    }
    if (d->output) {
        /* Internal read/modify/write spans are at most one raster row. */
        return d->checked_lanes == 3 && n && n <= 320 && a >= d->output &&
               a - d->output <= TILE_BYTES - n;
    }
    return n && n <= FRAME && a >= d->target && a - d->target <= FRAME - n;
}

static bool gpu_bitmap_span(S1GPU *d, uint32_t dma, uint32_t bytes, uint32_t p152);

static bool gpu_batch21_texture(S1GPU *d, uint64_t a, uint64_t n)
{
    return d->bitmap_current.valid && d->bitmap_current.context_valid &&
           d->bitmap_current.batch == d->pair.pairs + 1 &&
           a == d->bitmap_current.dma &&
           n == d->bitmap_current.bytes &&
           gpu_bitmap_span(d, (uint32_t)a, (uint32_t)n, d->bitmap_current.p152);
}

static S1BitmapWitness *gpu_bitmap_witness_find(S1GPU *d, uint32_t dma,
                                                 uint32_t bytes, uint32_t p152,
                                                 uint32_t p156, uint32_t p158)
{
    for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
        S1BitmapWitness *w = &d->bitmap_witnesses[i];
        if (w->valid && w->dma == dma && w->bytes == bytes &&
            w->p152 == p152 && w->p156 == p156 && w->p158 == p158 &&
            w->g_low == d->g_low && w->g_high == d->g_high &&
            w->g_length == d->g_length) return w;
    }
    return NULL;
}

static bool gpu_bitmap_span(S1GPU *d, uint32_t dma, uint32_t bytes, uint32_t p152)
{
    if (!bytes || (dma & 3) || bytes > OBJECT_BYTES || dma > UINT32_MAX - bytes ||
        dma < d->g_low || (uint64_t)dma + bytes > (uint64_t)d->g_low + d->g_length ||
        d->g_high != (uint64_t)d->g_low + 0x80000000ULL ||
        (uint64_t)d->g_high + dma - d->g_low + bytes > UINT32_MAX ||
        d->bitmap_read_bytes > BITMAP_READ_BUDGET ||
        bytes > BITMAP_READ_BUDGET - d->bitmap_read_bytes) return false;
    if (!gpu_ram(d, dma, bytes, false) ||
        !gpu_ram(d, d->g_high + dma - d->g_low, bytes, true)) return false;
    for (unsigned i = 0; i < OBJECT_SNAPSHOTS; i++) {
        const S1GPUImage *image = &d->images[i];
        if (image->occupied && gpu_overlap(dma, bytes, image->dma, image->bytes)) return false;
    }
    for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
        const S1BitmapWitness *w = &d->bitmap_witnesses[i];
        if (w->valid && gpu_overlap(dma, bytes, w->dma, w->bytes) &&
                 !(w->dma == dma && w->bytes == bytes)) return false;
    }
    for (unsigned i = 0; i < d->anchor_count; i++) {
        if (gpu_overlap(dma, bytes, d->anchors[i] & 0x7fffffffu,
                        d->anchor_bytes[i])) return false;
    }
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        unsigned header_bytes = r->kind == 'W' ? S1_GPU_OBJECT_W_BYTES : S1_GPU_OBJECT_D_BYTES;
        if (gpu_overlap(dma, bytes, r->address & 0x7fffffffu, header_bytes)) return false;
        if (r->kind == 'D' && r->known_live && r->header_valid) {
            uint32_t a = ldl_le_p(r->raw + 8), n = ldl_le_p(r->raw + 12);
            if (n && gpu_overlap(dma, bytes, a, n) &&
                !gpu_bitmap_alias_layout(d, r, dma, bytes, p152)) return false;
        }
    }
    return
           !gpu_overlap(dma, bytes, d->main_slots[0], FRAME) &&
           !gpu_overlap(dma, bytes, d->main_slots[1], FRAME) &&
           !gpu_overlap(dma, bytes, d->dma[0], d->len[0]) &&
           !gpu_overlap(dma, bytes, d->dma[1], d->len[1]) &&
           !gpu_overlap(dma, bytes, d->command_start[0], d->command_bytes[0]) &&
           !gpu_overlap(dma, bytes, d->command_start[1], d->command_bytes[1]) &&
           !gpu_overlap(dma, bytes, TILE0_DMA, TILE_BYTES) &&
           !gpu_overlap(dma, bytes, TILE1_DMA, TILE_BYTES) &&
           !gpu_overlap(dma, bytes, d->texture_dma, 3 * 3584);
}

/* Occupied records include invalid witnesses. Never rebaseline their storage,
 * reuse an old slot, or turn an invalidated generation into a fresh capture. */
static bool gpu_bitmap_first_use_available(S1GPU *d, uint32_t dma, uint32_t bytes)
{
    if (d->bitmap_witness_count >= BITMAP_WITNESS_CAP) return false;
    for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
        const S1BitmapWitness *w = &d->bitmap_witnesses[i];
        if (gpu_overlap(dma, bytes, w->dma, w->bytes)) return false;
    }
    return true;
}

/* Revalidate the live G header, using the metadata reader's identity mapping
 * and cumulative budget. No cached G identity is sufficient for a transfer. */
static bool gpu_bitmap_g_live(S1GPU *d)
{
    uint8_t live[sizeof d->g_submit];
    return d && current_cpu && !d->objects.poisoned &&
           s1_gpu_objects_read(&d->objects, current_cpu, d->high, d->low,
                               0x026e963c, live, sizeof live, false) &&
           !memcmp(live, d->g_submit, sizeof live) &&
           (uint32_t)ldl_le_p(live + 4) == d->g_low &&
           (uint32_t)ldl_le_p(live + 8) == d->g_high &&
           (uint32_t)ldl_le_p(live + 12) == d->g_length;
}

/* Capture every exact live D alias within the cap, retaining each independent
 * generation and both raw snapshots. This is not allocator ownership. */
static bool gpu_bitmap_alias(S1GPU *d, S1BitmapCurrent *lease, bool capture)
{
    unsigned matches = 0;
    bool ok = lease->valid && gpu_bitmap_alias_set(d, lease->dma, lease->bytes,
        lease->p152, &lease->aliases, capture, true, &matches);
    if (capture && d->bitmap_alias_logs < 64) {
        TRACE("bitmap alias-capture record=%u max_records=64 batch=%" PRIu64
              " job=%u dma=%08x matches=%u count=%u cap=%u captured=%u\n",
              ++d->bitmap_alias_logs, lease->batch, lease->job, lease->dma,
              matches, lease->aliases.count, BITMAP_ALIAS_CAP, ok);
    }
    return ok;
}

/* Bounded observation only. D headers are not treated as bitmap owners: the
 * registry does not establish that their address fields describe allocation
 * lifetime. Reuse additionally requires the exact original live D alias set.
 * This dump records coincident D metadata without granting permission. */
static void gpu_bitmap_candidates(S1GPU *d, const S1BitmapCurrent *lease)
{
    if (!d || !lease || !lease->valid || d->bitmap_candidate_logs >= 32) return;
    unsigned record = ++d->bitmap_candidate_logs;
    TRACE("bitmap candidates record=%u max_records=32 batch=%" PRIu64
          " job=%u cpu=%d dma=%08x bytes=%u p152=%08x p155=%08x p156=%08x p158=%08x"
          " Graw=%08x,%08x,%08x,%08x G=%08x,%08x,%08x relation=unproven\n",
          record, lease->batch, lease->job, current_cpu ? current_cpu->cpu_index : -1,
          lease->dma, lease->bytes, lease->p152, lease->dma, lease->p156, lease->p158,
          ldl_le_p(d->g_submit), ldl_le_p(d->g_submit + 4),
          ldl_le_p(d->g_submit + 8), ldl_le_p(d->g_submit + 12),
          d->g_low, d->g_high, d->g_length);
    unsigned emitted = 0, total = 0;
    for (unsigned i = 0; i < d->objects.object_count; i++) {
        const S1GPUObjectRecord *r = &d->objects.objects[i];
        uint32_t dma = ldl_le_p(r->raw + 8);
        uint32_t bytes = ldl_le_p(r->raw + 12);
        if (r->kind != 'D' || (!r->known_live && !r->pending_rebind) ||
            !bytes || !gpu_overlap(lease->dma, lease->bytes, dma, bytes)) continue;
        total++;
        if (emitted >= 8) continue;
        TRACE("bitmap candidate slot=%u address=%08x event=%u generation=%" PRIu64
              " live=%u pending=%u header=%u submit=%u source_r5=%08x"
              " raw=%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x"
              " submitted=%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x,%08x\n",
              i, r->address, r->event, r->generation, r->known_live, r->pending_rebind,
              r->header_valid, r->submit_valid, r->source_r5,
              ldl_le_p(r->raw), ldl_le_p(r->raw + 4), ldl_le_p(r->raw + 8),
              ldl_le_p(r->raw + 12), ldl_le_p(r->raw + 16), ldl_le_p(r->raw + 20),
              ldl_le_p(r->raw + 24), ldl_le_p(r->raw + 28),
              ldl_le_p(r->raw + 32), ldl_le_p(r->raw + 36),
              ldl_le_p(r->submit_raw), ldl_le_p(r->submit_raw + 4),
              ldl_le_p(r->submit_raw + 8), ldl_le_p(r->submit_raw + 12),
              ldl_le_p(r->submit_raw + 16), ldl_le_p(r->submit_raw + 20),
              ldl_le_p(r->submit_raw + 24), ldl_le_p(r->submit_raw + 28),
              ldl_le_p(r->submit_raw + 32), ldl_le_p(r->submit_raw + 36));
        emitted++;
    }
    TRACE("bitmap candidate record=%u overlaps=%u emitted=%u max_aliases=8\n",
          record, total, emitted);
}

static bool gpu_texture(S1GPU *d, uint64_t a, uint64_t n)
{
    return !d->output && n == 3584 && a >= d->texture_dma && a - d->texture_dma < 3 * n &&
           (a - d->texture_dma) % n == 0 &&
           gpu_ram(d, d->texture_pa + (a - d->texture_dma), n, true);
}

static bool gpu_tile_texture(S1GPU *d, uint64_t a, uint64_t n)
{
    if (d->output || n != TILE_BYTES || (a != TILE0_DMA && a != TILE1_DMA) ||
        !d->tile_valid[a == TILE1_DMA]) return false;
    if (d->pin) {
        return d->pin->batch == d->pair.pairs + 1 && d->checked_lanes == 3 &&
               ((d->pin->batch == 12 && a == TILE0_DMA) ||
                (d->pin->batch == 14 && a == TILE1_DMA) ||
                (d->pin->batch == 20 && d->tile_reads < 2 &&
                 a == gpu_tiles[d->tile_reads]));
    }
    /* Reuse only published fixed tiles, after this submission's two live
     * command snapshots and a main-frame target have actually been checked.
     * gpu_prepare retains the tile/commands/targets nonoverlap checks; range
     * and load still require both RAM aliases, original bytes and saved SHA. */
    return d->loaded_lanes == 3 && !d->batch21 && !d->small &&
           !d->object_rejected && d->target_jobs &&
           d->main_target_jobs == d->target_jobs &&
           (d->target == d->main_slots[0] || d->target == d->main_slots[1]) &&
           d->target >= d->g_low && (uint64_t)d->target + FRAME <=
               (uint64_t)d->g_low + d->g_length &&
           d->dest == (uint64_t)d->g_high + d->target - d->g_low &&
           a >= d->g_low && a + n <= (uint64_t)d->g_low + d->g_length &&
           TILE_PA(a) == (uint64_t)d->g_high + a - d->g_low;
}

static bool gpu_range(void *opaque, uint64_t a, uint64_t n, bool write)
{
    S1GPU *d = opaque;
    if (d->object_rejected) return false;
    if (write && d->small) {
        return a == d->small->dma && n == d->small->bytes &&
               gpu_image_aliases(d, d->small, false);
    }
    if (!write && gpu_image_find(d, a, n)) {
        gpu_refresh_object_headers(d);
        S1GPUImage *image = gpu_image_find(d, a, n);
        bool allowed = gpu_image_texture(d, a, n);
        if (!allowed && d->diag70_image_denials < 4) {
            d->diag70_image_denials++;
            bool alias_ok = image && gpu_image_aliases(d, image, false);
            TRACE("diag70 image-denied record=%u dma=%08" PRIx64 " n=%" PRIu64
                  " image=%08x/%u/%ux%u/%u occupied=%u valid=%u verified=%u "
                  "small=%u pin=%u poisoned=%u poison_reason=%u object_bytes=%" PRIu64 "/%u "
                  "alias=%u submit=%" PRIu64 " events=%u\n",
                  d->diag70_image_denials,a,n,image?image->dma:0,image?image->bytes:0,
                  image?image->width:0,image?image->height:0,image?image->stride:0,
                  image?image->occupied:0,image?image->valid:0,
                  image&&d->object_verified==image->pixels,image==d->small,!!d->pin,
                  d->objects.poisoned,d->objects.poison_reason,d->objects.bytes_read,
                  S1_GPU_OBJECT_BYTE_CAP,alias_ok,d->objects.submit_count,
                  d->objects.event_count);
        }
        if (!allowed) gpu_diag23_image_denied(d, image, a, n);
        return allowed;
    }
    if (d->pin && d->pin->batch == 20 && write &&
        a == d->target && n == FRAME) {
        return d->checked_lanes == 3;
     }
     if (d->output && write) {
        return d->checked_lanes == 3 && a == d->output && n == TILE_BYTES;
    }
    if (!write && gpu_tile_texture(d, a, n)) {
        return gpu_ram(d, a, n, false) && gpu_ram(d, TILE_PA(a), n, true);
    }
    if (!write && d->main_copy_pending && current_cpu && current_cpu->cpu_index == 2 &&
        a == d->main_copy_source && n == FRAME &&
        gpu_ram(d, a, n, false) && gpu_ram(d, d->g_high + a - d->g_low, n, true)) return true;
    if ((!d->output && gpu_pixel(d, a, n)) || (!write && ((a == d->dma[0] && n == d->len[0]) ||
                                         (a == d->dma[1] && n == d->len[1]) ||
                                         gpu_texture(d, a, n) ||
                                          gpu_batch21_texture(d, a, n)))) {
        return true;
    }
    if (!write && d->pair.pairs == 40 && d->diag40_denials < 31 && current_cpu &&
        current_cpu->cpu_index == 2) {
        d->diag40_denials++;
        TRACE("diag40 deny=%u pair=41 dma=%08" PRIx64 " n=%" PRIu64
              " job_context=unavailable stage=range_allowlist_miss max_denials=31\n",
              d->diag40_denials, a, n);
    }
    TRACE("denied %c dma=%08" PRIx64 " n=%" PRIu64 "\n", write ? 'W' : 'R', a, n);
    return false;
}

bool s1_gpu_batch21_begin_job(MC892OSD *s, unsigned job, uint32_t p152,
                              uint32_t p155, uint32_t p156, uint32_t p158)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core) return false;
    memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
    d->batch21_current = NULL;
    uint32_t width = p152 >> 16, height = p152 & 0xffff;
    uint32_t sample_width = p158 >> 16, sample_height = p158 & 0xffff;
    uint64_t size64 = (uint64_t)width * height * 4;
    if (!current_cpu || current_cpu->cpu_index != 2 || d->object_rejected ||
        d->loaded_lanes != 3 || !job || job > 4096 ||
        p156 != 0x001b0020 || !width || !height || width > 512 || height > 512 ||
        !sample_width || !sample_height || sample_width > width ||
        sample_height > height || size64 > OBJECT_BYTES || size64 > UINT32_MAX) return false;
    uint32_t size = size64;

    /* Preserve the original pinned seed sequence, including its optional D
     * baseline. Generic first use below requires a complete live D set. */
    if (d->pair.pairs == 20 && d->checked_lanes == 3 && current_cpu &&
        current_cpu->cpu_index == 2 && job == d->batch21_jobs + 1 && job <= 31) {
        d->batch21 = true;
        d->batch21_jobs = job;
        if (job <= 3) return p152 == 0x00500030 && p158 == 0x00500030;
        const S1BitmapPin *pin = &gpu_batch21_bitmaps[job - 4];
        uint32_t image = job == 18 ? 0x00100160 : 0x00200160;
        uint32_t dims = job == 18 ? 0x0010015a : 0x0016015a;
        if (pin->job != job || p152 != image || p155 != pin->dma ||
            p158 != dims || pin->bytes != size ||
            !gpu_bitmap_span(d, p155, size, p152)) return false;
        for (unsigned i = 0; i < d->bitmap_witness_count; i++) {
            S1BitmapWitness *w = &d->bitmap_witnesses[i];
            if (gpu_overlap(p155, size, w->dma, w->bytes) &&
                !(w->dma == p155 && w->bytes == size && w->p152 == p152 &&
                  w->p156 == p156 && w->p158 == p158 && w->valid)) return false;
        }
        d->bitmap_current.valid = true;
        d->bitmap_current.seed = pin;
        d->bitmap_current.dma = p155; d->bitmap_current.bytes = size;
        d->bitmap_current.p152 = p152; d->bitmap_current.p156 = p156;
        d->bitmap_current.p158 = p158;
        d->bitmap_current.batch = d->pair.pairs + 1;
        d->bitmap_current.job = job;
        /* This is pending parser state only. Capture live alias evidence in
         * the actual mode-2 context, preserving the original pinned reads. */
        gpu_bitmap_candidates(d, &d->bitmap_current);
        d->batch21_current = pin;
        return true;
    }

    /* A later submit may stage a known resource or a never-witnessed span.
     * Staging alone authorizes no metadata or pixel read; mode 2 owns capture. */
    if (d->output || !gpu_bitmap_span(d, p155, size, p152)) return false;
    S1BitmapWitness *w = gpu_bitmap_witness_find(d, p155, size, p152, p156, p158);
    if (!w && !gpu_bitmap_first_use_available(d, p155, size)) {
        if (d->bitmap_denials < 128) {
            d->bitmap_denials++;
            TRACE("bitmap witness-miss record=%u dma=%08x bytes=%u reason=history_overlap_or_capacity\n",
                  d->bitmap_denials, p155, size);
        }
        return false;
    }
    d->bitmap_current.valid = true;
    d->bitmap_current.witness = w;
    d->bitmap_current.first_use = !w;
    d->bitmap_current.dma = p155; d->bitmap_current.bytes = size;
    d->bitmap_current.p152 = p152; d->bitmap_current.p156 = p156;
    d->bitmap_current.p158 = p158;
    d->bitmap_current.batch = d->pair.pairs + 1;
    d->bitmap_current.job = job;
    if (w) d->bitmap_current.aliases = w->aliases;
    gpu_bitmap_candidates(d, &d->bitmap_current);
    /* A parser launch can inherit bitmap-looking registers during an ordinary
     * solid job. Only the real mode-2 context may test and retire this witness. */
    return true;
}

/* Exact retail full-frame copy observed in explore-178: mode 2 reads the
 * inactive main slot and draws it to the other currently selected main slot.
 * The live headers and physical aliases are rechecked before each allowance. */
static void gpu_main_copy_context(S1GPU *d, const MC892DMPBank *p)
{
    d->main_copy_pending = false;
    d->main_copy_snapshot = NULL;
    if (!p || !current_cpu || current_cpu->cpu_index != 2 || d->output || d->pin ||
        d->small || d->object_rejected || d->loaded_lanes != 3 ||
        !d->target_jobs || d->main_target_jobs != d->target_jobs ||
        !p->written[0x184] || !p->written[0x152] || !p->written[0x155] ||
        !p->written[0x156] || !p->written[0x158] || !p->written[0x1a3] ||
        !p->written[0x1a4] || !dmp_known(p, 0x184, 3) ||
        !dmp_known(p, 0x152, 15) || !dmp_known(p, 0x155, 15) ||
        !dmp_known(p, 0x156, 15) || !dmp_known(p, 0x158, 15) ||
        !dmp_known(p, 0x1a3, 15) || !dmp_known(p, 0x1a4, 15) ||
        p->words[0x184] != 2 || p->words[0x152] != 0x064004b0 ||
        p->words[0x156] != 0x001b0020 || p->words[0x158] != 0x064004b0 ||
        p->words[0x1a3] != 0x04b00640 || p->words[0x1a4] != d->target ||
        (d->target != d->main_slots[0] && d->target != d->main_slots[1])) return;
    unsigned target = d->target == d->main_slots[1];
    uint32_t source = p->words[0x155];
    if (source != d->main_slots[target ^ 1] || source == d->target) return;
    uint8_t g[16], w[56], desc[32];
    if (!gpu_object(d, 0x026e963c, g, sizeof g) || memcmp(g, d->g_submit, sizeof g) ||
        !gpu_object(d, d->anchors[3], w, sizeof w) ||
        memcmp(w, d->main_w_raw, sizeof w) ||
        ldl_le_p(w + 24 + 4 * target) != d->anchors[6 + target] ||
        ldl_le_p(w + 24 + 4 * (target ^ 1)) != d->anchors[6 + (target ^ 1)] ||
        !gpu_object(d, d->anchors[6 + target], desc, sizeof desc) ||
        memcmp(desc, d->main_desc_raw[target], sizeof desc) ||
        !gpu_object(d, d->anchors[6 + (target ^ 1)], desc, sizeof desc) ||
        memcmp(desc, d->main_desc_raw[target ^ 1], sizeof desc) ||
        !gpu_ram(d, source, FRAME, false) ||
        !gpu_ram(d, d->g_high + source - d->g_low, FRAME, true)) return;
    d->main_copy_source = source;
    d->main_copy_pending = true;
}

/* Called only by the real mode-2 DMP draw, after target/path/affine validation,
 * immediately before its texture range request. Accumulated written bits are
 * the parser's effective register provenance, including valid inherited words. */
static void gpu_bitmap_job_context(MC892OSD *s, const MC892DMPBank *g,
                                   const MC892DMPBank *p)
{
    S1GPU *d = s ? s->opaque : NULL;
    if (!d || s != &d->pair.core || s->dmp_memory.opaque != d) return;
    gpu_refresh_object_headers(d);
    gpu_main_copy_context(d, p);
    S1BitmapCurrent *lease = &d->bitmap_current;
    lease->context_valid = false;
    if (!lease->valid || !g || !p || lease->batch != d->pair.pairs + 1 ||
        d->loaded_lanes != 3 || d->object_rejected || !current_cpu ||
        current_cpu->cpu_index != 2 || (p->words[0x184] & 15) != 2 ||
        !p->written[0x184] || !p->written[0x152] || !p->written[0x155] ||
        !p->written[0x156] || !p->written[0x158] ||
        !p->written[0x1a3] || !p->written[0x1a4] ||
        !dmp_known(p, 0x184, 3) || !dmp_known(p, 0x152, 15) ||
        !dmp_known(p, 0x155, 15) || !dmp_known(p, 0x156, 15) ||
        !dmp_known(p, 0x158, 15) || !dmp_known(p, 0x1a3, 15) ||
        !dmp_known(p, 0x1a4, 15) ||
        p->words[0x152] != lease->p152 || p->words[0x155] != lease->dma ||
        p->words[0x156] != lease->p156 || p->words[0x158] != lease->p158 ||
        p->words[0x1a3] != 0x04b00640 ||
        p->words[0x1a4] != d->target ||
        (d->target != d->main_slots[0] && d->target != d->main_slots[1]) ||
        !gpu_bitmap_span(d, lease->dma, lease->bytes, lease->p152) ||
        (lease->first_use &&
         !gpu_bitmap_first_use_available(d, lease->dma, lease->bytes)) ||
        !gpu_bitmap_g_live(d)) return;
    if (lease->seed) {
        /* A pinned seed may still read without D evidence; only a fully
         * captured set can authorize a later reuse of its saved content. */
        gpu_bitmap_alias(d, lease, true);
    } else if (!gpu_bitmap_alias(d, lease, lease->first_use)) {
        if (lease->witness) lease->witness->valid = false;
        if (d->bitmap_denials < 128) {
            TRACE("bitmap witness-miss record=%u seq=%" PRIu64
                  " dma=%08x bytes=%u alias_count=%u reason=no_unchanged_D_alias_set\n",
                  ++d->bitmap_denials, lease->witness ? lease->witness->sequence : 0,
                  lease->dma, lease->bytes, lease->aliases.count);
        }
        lease->valid = false;
        return;
    }
    lease->context_valid = true;
}

static bool gpu_bitmap_witness_content(S1BitmapWitness *w, const char *sha)
{
    if (!w || !w->valid || strcmp(w->sha, sha)) {
        if (w) w->valid = false;
        return false;
    }
    return true;
}

static bool gpu_bitmap_witness_seed(S1GPU *d, const S1BitmapCurrent *lease,
                                    const char *sha, S1BitmapWitness **result)
{
    if (!d || !lease || !lease->valid || (!lease->seed && !lease->first_use) ||
        !sha || !result) return false;
    if (lease->first_use && (!lease->context_valid || !lease->aliases.valid ||
        !gpu_bitmap_first_use_available(d, lease->dma, lease->bytes))) return false;
    S1BitmapWitness *w = gpu_bitmap_witness_find(d, lease->dma, lease->bytes,
        lease->p152, lease->p156, lease->p158);
    if (w) {
        if (!gpu_bitmap_witness_content(w, sha)) return false;
        *result = w;
        return true;
    }
    if (d->bitmap_witness_count >= BITMAP_WITNESS_CAP) return false;
    S1BitmapWitness captured = {0};
    captured.valid = true;
    captured.dma = lease->dma; captured.bytes = lease->bytes;
    captured.p152 = lease->p152; captured.p156 = lease->p156; captured.p158 = lease->p158;
    captured.g_low = d->g_low; captured.g_high = d->g_high; captured.g_length = d->g_length;
    captured.aliases = lease->aliases;
    captured.sequence = d->bitmap_sequence + 1;
    g_strlcpy(captured.sha, sha, sizeof captured.sha);
    w = &d->bitmap_witnesses[d->bitmap_witness_count];
    *w = captured;
    d->bitmap_sequence = captured.sequence;
    d->bitmap_witness_count++;
    *result = w;
    return true;
}

static bool gpu_load(void *opaque, uint64_t a, void *dst, size_t n)
{
    S1GPU *d = opaque;
    if (d->object_rejected) return false;
    if (gpu_image_find(d, a, n) && (!d->small ||
        a < d->small->dma || a >= (uint64_t)d->small->dma + d->small->bytes)) {
        if (!gpu_image_texture(d, a, n)) return false;
        S1GPUImage *image = gpu_image_find(d, a, n);
        if (!gpu_image_live_headers(d, image) ||
            !gpu_read_ram(image->cpu, dst, n) || memcmp(dst, image->pixels, n) ||
            !gpu_image_live_headers(d, image)) {
            image->valid = false;
            return false;
        }
        g_autofree char *sha = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);
        if (strcmp(sha, image->sha)) {
            image->valid = false;
            return false;
        }
        d->object_verified = dst;
        d->object_texture = image;
        return true;
    }
    if (d->main_copy_pending && current_cpu && current_cpu->cpu_index == 2 &&
        a == d->main_copy_source && n == FRAME) {
        d->main_copy_pending = false; /* Consume permission before any transfer. */
        if (d->main_copy_reads >= 8) return false;
        d->main_copy_reads++; /* Failed transfers consume the bounded attempt too. */
        if (!gpu_ram(d, a, n, false) ||
            !gpu_ram(d, d->g_high + a - d->g_low, n, true) ||
            !gpu_read_ram(d->g_high + a - d->g_low, dst, n) ||
            !gpu_ram(d, a, n, false) ||
            !gpu_ram(d, d->g_high + a - d->g_low, n, true)) return false;
        d->main_copy_snapshot = dst;
        TRACE("main-copy-read batch=%" PRIu64 " source=%08x target=%08x bytes=%u attempt=%u cap=8\n",
              d->pair.pairs + 1, (uint32_t)a, d->target, FRAME, d->main_copy_reads);
        return true;
    }
    if (gpu_pixel(d, a, n)) {
        memcpy(dst, d->frame + (a - (d->small ? d->small->dma :
                                   d->output ? d->output : d->target)), n);
        return true;
    }
    for (unsigned i = 0; i < 2; i++) {
        if (a == d->dma[i] && n == d->len[i] && gpu_read_ram(d->pa[i], dst, n)) {
            g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);
            TRACE("input%u=%s\n", i, hash);
            if (d->pin) {
                if (strcmp(hash, d->pin->lane[i].sha)) {
                    return false;
                }
                d->checked_lanes |= 1u << i;
            }
            d->loaded_lanes |= 1u << i;
            return true;
        }
    }
    if (gpu_tile_texture(d, a, n)) {
        unsigned t = a == TILE1_DMA;
        uint32_t pa = TILE_PA(gpu_tiles[t]);
        if (d->verified_snapshot) return false;
        if (d->pin && d->pin->batch == 20) {
            if (d->tile_loads[t] ||
                (t == 1 && d->span_rows[0] != 48)) {
                return false;
            }
            d->tile_loads[t]++;
        }
        if (!gpu_ram(d, a, n, false) || !gpu_ram(d, pa, n, true) ||
            !gpu_read_ram(pa, dst, n) || memcmp(dst, d->tile[t], n)) {
            return false;
        }
        g_autofree char *digest = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);
        if (strcmp(digest, d->tile_sha[t])) {
            return false;
        }
        d->verified_snapshot = dst;
        d->verified_dma = a;
        return true;
    }
    if (d->bitmap_current.valid && a == d->bitmap_current.dma &&
        n == d->bitmap_current.bytes) {
        /* A rejected or absent draw context must not consume a pending lease. */
        if (!d->bitmap_current.context_valid ||
            d->bitmap_current.batch != d->pair.pairs + 1) return false;
        S1BitmapCurrent lease = d->bitmap_current;
        /* Consume before attempting a transfer, including every failure. */
        memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
        d->batch21_current = NULL;
        uint32_t pa = d->g_high + (uint32_t)a - d->g_low;
        if (!lease.context_valid || lease.batch != d->pair.pairs + 1 ||
            (lease.first_use &&
             !gpu_bitmap_first_use_available(d, lease.dma, lease.bytes)) ||
            !gpu_bitmap_span(d, lease.dma, lease.bytes, lease.p152) ||
            !gpu_bitmap_g_live(d) ||
            ((!lease.seed || lease.aliases.valid) && !gpu_bitmap_alias(d, &lease, false))) {
            if (lease.witness) lease.witness->valid = false;
            TRACE("bitmap witness-miss seq=%" PRIu64 " dma=%08x bytes=%zu reason=live_mapping\n",
                  lease.witness ? lease.witness->sequence : 0, lease.dma, n);
            return false;
        }
        /* Charge attempts, including content or post-read metadata failures. */
        d->bitmap_reads++;
        d->bitmap_read_bytes += n;
        if (!gpu_read_ram(pa, dst, n) || !gpu_bitmap_g_live(d) ||
            ((!lease.seed || lease.aliases.valid) && !gpu_bitmap_alias(d, &lease, false))) {
            if (lease.witness) lease.witness->valid = false;
            TRACE("bitmap witness-miss dma=%08x bytes=%zu reason=transfer_or_postcheck\n",
                  lease.dma, n);
            return false;
        }
        g_autofree char *sha = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);
        if (lease.witness && !gpu_bitmap_witness_content(lease.witness, sha)) {
            TRACE("bitmap witness-miss seq=%" PRIu64 " dma=%08x bytes=%zu reason=content_changed\n",
                  lease.witness->sequence, lease.dma, n);
            memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
            return false;
        }
        if (lease.seed || lease.first_use) {
            S1BitmapWitness *w = NULL;
            if (!gpu_bitmap_witness_seed(d, &lease, sha, &w)) {
                TRACE("bitmap witness-miss seq=%" PRIu64 " dma=%08x bytes=%zu reason=seed_content_changed\n",
                      w ? w->sequence : 0, lease.dma, n);
                memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
                return false;
            }
            TRACE("bitmap witness-%s seq=%" PRIu64 " dma=%08x pa=%08x bytes=%zu sha=%s "
                   "G=%08x,%08x,%08x descriptor=%08x,%08x,%08x alias_count=%u alias_captured=%u\n",
                   lease.first_use ? "first-use" : "seed", w->sequence,
                  w->dma, pa, n, w->sha, w->g_low, w->g_high, w->g_length,
                  w->p152, w->p156, w->p158, w->aliases.count, w->aliases.valid);
            if (lease.seed && lease.seed->job < 32) {
                d->batch21_reads++;
                d->batch21_read_bytes += n;
            }
        } else {
            if (!gpu_bitmap_witness_content(lease.witness, sha)) {
                TRACE("bitmap witness-miss seq=%" PRIu64 " dma=%08x bytes=%zu reason=content_changed\n",
                      lease.witness->sequence, lease.dma, n);
                memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
                return false;
            }
            TRACE("bitmap witness-hit seq=%" PRIu64 " dma=%08x pa=%08x bytes=%zu sha=%s alias_count=%u\n",
                  lease.witness->sequence, lease.dma, pa, n, sha, lease.aliases.count);
        }
        memset(&d->bitmap_current, 0, sizeof d->bitmap_current);
        d->batch21_current = NULL;
        return true;
    }
    if (gpu_texture(d, a, n)) {
        uint32_t pa = d->texture_pa + (a - d->texture_dma);
        if (!gpu_read_ram(pa, dst, n)) {
            return false;
        }
        g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);
        TRACE("bitmap dma=%08" PRIx64 " pa=%08x n=%zu sha=%s\n", a, pa, n, hash);
        return true;
    }
    return false;
}

static bool gpu_tile_rgba(MC892OSD *s, uint32_t dma, const uint8_t *data, uint32_t target)
{
    S1GPU *d = s->opaque;
    if (!d || s->dmp_memory.opaque != d || s->dmp_memory.read != gpu_load ||
        s != &d->pair.core || !gpu_tile_texture(d, dma, TILE_BYTES) ||
        !data || d->verified_snapshot != data || d->verified_dma != dma ||
        target != d->target) {
        return false;
    }
    /* Consume only the very snapshot checked by the preceding RAM read. */
    d->verified_snapshot = NULL;
    d->verified_dma = 0;
    d->tile_reads++;
    d->tile_read_bytes += TILE_BYTES;
    TRACE("offscreen ram batch=%" PRIu64 " dma=%08x pa=%08x bytes=%u sha=%s rgba=1\n",
          d->pair.pairs + 1, dma, TILE_PA(dma), TILE_BYTES, d->tile_sha[dma == TILE1_DMA]);
    return true;
}

static bool gpu_store(void *opaque, uint64_t a, const void *src, size_t n)
{
    S1GPU *d = opaque;
    if (!gpu_pixel(d, a, n)) {
        return false;
    }
    if (d->pin && d->pin->batch == 20) {
        d->span_rows[d->tile_reads - 1]++;
    }
    memcpy(d->frame + (a - (d->small ? d->small->dma :
                           d->output ? d->output : d->target)), src, n);
    return true;
}

/* Validate a fully witnessed main-frame empty band submission. The caller
 * emits its receipt after pair completion; this performs no guest transfers. */
static bool gpu_complete_empty(MC892OSD *c, uint64_t jobs)
{
    S1GPU *d = c ? c->opaque : NULL;
    if (!d) return false; /* No valid observer for a missing device. */
    unsigned reason = c != &d->pair.core ? 1 : c->dmp_memory.opaque != d ? 2 :
        !d->empty_prepared ? 3 : d->empty_pair != d->pair.pairs ? 4 :
        d->pair.fault ? 5 : !jobs ? 6 : d->pin ? 7 : d->output ? 8 :
        d->batch21 ? 9 : d->small ? 10 : d->object_rejected ? 11 :
        d->object_verified ? 12 : d->object_texture ? 13 :
        d->target_jobs != jobs ? 14 : d->main_target_jobs != jobs ? 15 :
        !d->target ? 16 :
        (d->target != d->main_slots[0] && d->target != d->main_slots[1]) ? 17 :
        d->target < d->g_low ? 18 : (uint64_t)d->target + FRAME >
            (uint64_t)d->g_low + d->g_length ? 19 :
        d->dest != (uint64_t)d->g_high + d->target - d->g_low ? 20 : 0;
    if (reason) {
        s1_pair_diag(&d->pair, "complete_empty_context", reason, jobs, &d->empty_before);
        return false;
    }
    const MC892DMPStats *stats = &c->dmp_stats, *before = &d->empty_before;
    reason = stats->rejected_batches ? 1 : stats->failed_jobs ? 2 :
        stats->skipped_primitives ? 3 : before->rejected_batches ? 4 :
        before->failed_jobs ? 5 : before->skipped_primitives ? 6 :
        d->writes != before->pixels_written ? 7 : d->jobs != before->rendered_jobs ? 8 :
        stats->pixels_written != before->pixels_written ? 9 :
        stats->completed_jobs - before->completed_jobs != jobs ? 10 :
        stats->rendered_jobs - before->rendered_jobs != jobs ? 11 :
        stats->empty_band_jobs - before->empty_band_jobs != jobs ? 12 : 0;
    s1_pair_diag(&d->pair, "complete_empty_stats", reason, jobs, before);
    return !reason;
}

static bool gpu_publish(MC892OSD *c)
{
    S1GPU *d = c->opaque;
    MC892DMPStats *stats = &c->dmp_stats;
    if (d->object_rejected || d->object_verified) return false;
    if (d->small) {
        S1GPUImage *image = d->small;
        uint64_t pixels = stats->pixels_written - d->writes;
        if (d->pin || d->batch21 || !d->target_jobs || !pixels ||
            pixels > (uint64_t)d->target_jobs * image->width * image->height ||
            stats->rendered_jobs - d->jobs != d->target_jobs ||
            stats->last_target != image->dma ||
            !gpu_image_live_headers(d, image) ||
            address_space_write(&address_space_memory, image->cpu,
                                MEMTXATTRS_UNSPECIFIED, d->frame, image->bytes) != MEMTX_OK ||
            !gpu_read_ram(image->cpu, d->verify, image->bytes) ||
            memcmp(d->frame, d->verify, image->bytes) ||
            !gpu_image_live_headers(d, image)) return false;
        g_autofree char *sha = g_compute_checksum_for_data(G_CHECKSUM_SHA256,
                                                          d->verify, image->bytes);
        memcpy(image->pixels, d->verify, image->bytes);
        g_strlcpy(image->sha, sha, sizeof image->sha);
        image->valid = true;
        TRACE("object published batch=%" PRIu64 " dma=%08x cpu=%08x bytes=%u "
              "layout=%ux%u/%u jobs=%u writes=%" PRIu64 " sha=%s rgba=1\n",
              d->pair.pairs + 1, image->dma, image->cpu, image->bytes,
              image->width, image->height, image->stride, d->target_jobs, pixels, sha);
        return true;
    }
    if (d->verified_snapshot || (d->pin && d->checked_lanes != 3)) {
        return false;
    }
    if (d->batch21 && (d->pair.pairs != 20 || d->batch21_jobs != 31 ||
        d->batch21_reads != 28 || d->batch21_read_bytes != 1239040 ||
        stats->rendered_jobs - d->jobs != 31 ||
        stats->failed_jobs != d->batch21_failed_before ||
        stats->skipped_primitives != d->batch21_skipped_before ||
        stats->pixels_written == d->writes ||
        d->batch21_current)) return false;
    if (d->output) {
        unsigned t = d->output == TILE1_DMA;
        uint32_t pa = TILE_PA(d->output);
        uint64_t pixels = stats->pixels_written - d->writes;
        if (d->output != gpu_tiles[t] || stats->last_target != d->output ||
            stats->rendered_jobs - d->jobs != 1 || !pixels || pixels > TILE_BYTES / 4 ||
            !gpu_ram(d, d->output, TILE_BYTES, false) || !gpu_ram(d, pa, TILE_BYTES, true) ||
            address_space_write(&address_space_memory, pa, MEMTXATTRS_UNSPECIFIED,
                                d->frame, TILE_BYTES) != MEMTX_OK ||
            !gpu_read_ram(pa, d->verify, TILE_BYTES) || memcmp(d->frame, d->verify, TILE_BYTES)) {
            return false;
        }
        g_autofree char *digest = g_compute_checksum_for_data(G_CHECKSUM_SHA256, d->verify, TILE_BYTES);
        memcpy(d->tile[t], d->verify, TILE_BYTES);
        g_strlcpy(d->tile_sha[t], digest, sizeof(d->tile_sha[t]));
        d->tile_valid[t] = true;
        TRACE("offscreen batch=%" PRIu64 " pa=%08x bytes=%u pixels=%" PRIu64 " after=%s\n",
              d->pair.pairs + 1, pa, TILE_BYTES, pixels, digest);
        return true;
    }
    if (d->pin && d->pin->batch == 20 &&
        (d->tile_reads != 2 || d->tile_read_bytes != 2 * TILE_BYTES ||
         d->tile_loads[0] != 1 || d->tile_loads[1] != 1 ||
         d->span_rows[0] != 48 || d->span_rows[1] != 48 ||
         stats->rendered_jobs - d->jobs != 2 ||
          stats->pixels_written - d->writes != 7680)) {
        return false;
    }
    if (d->pin && d->pin->batch != 20 &&
        (d->tile_reads != 1 || d->tile_read_bytes != TILE_BYTES ||
         stats->rendered_jobs - d->jobs != 1 ||
         stats->pixels_written - d->writes != TILE_BYTES / 4)) {
        return false;
    }
    if (d->pin && d->pin->batch == 20) {
        if (stats->last_target != d->target) {
            return false;
        }
        GChecksum *sum = g_checksum_new(G_CHECKSUM_SHA256);
        {
            for (unsigned row = 0; row < 48; row++) {
                unsigned y = 1137u + row;
                unsigned x = 924u;
                size_t n = 320u;
                uint64_t offset = (1199u - y) * 6400u + x * 4u;
                const uint8_t *pixels = d->frame + offset;
                if (!gpu_ram(d, d->target + offset, n, false) ||
                    !gpu_ram(d, d->dest + offset, n, true) ||
                    address_space_write(&address_space_memory, d->dest + offset,
                                        MEMTXATTRS_UNSPECIFIED, pixels, n) != MEMTX_OK ||
                    !gpu_read_ram(d->dest + offset, d->verify, n) ||
                    memcmp(pixels, d->verify, n)) {
                    g_checksum_free(sum);
                    return false;
                }
                g_checksum_update(sum, d->verify, n);
            }
        }
        gchar *hash = g_strdup(g_checksum_get_string(sum));
        g_checksum_free(sum);
        TRACE("offscreen followup batch=%" PRIu64 " reads=2 bytes=30720\n",
              d->pair.pairs + 1);
        TRACE("published batch=%" PRIu64 " pa=%08x jobs=2 writes=7680 after=%s\n",
              d->pair.pairs + 1, d->dest, hash);
        g_free(hash);
        return true;
    }
    if (stats->last_target != d->target || stats->pixels_written == d->writes ||
        address_space_write(&address_space_memory, d->dest, MEMTXATTRS_UNSPECIFIED,
                            d->frame, FRAME) != MEMTX_OK ||
        !gpu_read_ram(d->dest, d->verify, FRAME) || memcmp(d->frame, d->verify, FRAME)) {
        return false;
    }
    g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, d->verify, FRAME);
    if (d->tile_reads) {
        TRACE("offscreen followup batch=%" PRIu64 " reads=%" PRIu64 " bytes=%" PRIu64 "\n",
              d->pair.pairs + 1, d->tile_reads, d->tile_read_bytes);
    }
    TRACE("published batch=%" PRIu64 " pa=%08x jobs=%" PRIu64 " writes=%" PRIu64 " after=%s\n",
          d->pair.pairs + 1, d->dest, stats->rendered_jobs - d->jobs,
          stats->pixels_written - d->writes, hash);
    return true;
}

static void gpu_irq(void *opaque, unsigned irq, bool level)
{
    S1GPU *d = opaque;
    if (irq == 256) {
        TRACE("irq=256 level=%d\n", level);
        qemu_set_irq(d->irq, level);
    }
}

static void gpu_trace(S1GPU *d, hwaddr off, unsigned size, uint32_t v, char op, bool ok)
{
    if (d->logs < 512 || !ok) {
        TRACE("cpu=%d %c %04x/%u=%08x ok=%d pending=%u ack=%u\n",
              current_cpu ? current_cpu->cpu_index : -1, op, (unsigned)off, size, v,
              ok, d->pair.core.pending, d->pair.acked);
        d->logs++;
    }
    if (!ok) {
        d->pair.fault = true;
        TRACE("fault reject=%" PRIu64 " failed=%" PRIu64 " skipped=%" PRIu64 "\n",
              d->pair.core.dmp_stats.rejected_batches, d->pair.core.dmp_stats.failed_jobs,
              d->pair.core.dmp_stats.skipped_primitives);
    }
}

static uint64_t gpu_read(void *opaque, hwaddr off, unsigned size)
{
    S1GPU *d = opaque;
    uint32_t v = 0;
    qemu_mutex_lock(&d->mutex);
    if (!d->pair.fault) {
        bool ok = s1_pair_read(&d->pair, off, size, &v);
        gpu_trace(d, off, size, v, 'R', ok);
    }
    qemu_mutex_unlock(&d->mutex);
    return v;
}

static void gpu_write(void *opaque, hwaddr off, uint64_t v, unsigned size)
{
    S1GPU *d = opaque;
    qemu_mutex_lock(&d->mutex);
    if (!d->pair.fault) {
        uint64_t before_pairs = d->pair.pairs;
        MC892DMPStats before = d->pair.core.dmp_stats;
        bool ok = true;
        if (off == 0x10e0) {
            if (!d->pair.locked) {
                ok = false;
                s1_pair_diag(&d->pair, "prepare", 1, 0, &before);
            } else {
                ok = gpu_prepare(d);
                s1_pair_diag(&d->pair, "prepare", ok ? 0 : 2, 0, &before);
            }
        }
        if (ok) ok = s1_pair_write(&d->pair, off, size, v);
        MC892DMPStats after = d->pair.core.dmp_stats;
        if (ok && d->pair.pairs != before_pairs &&
            after.empty_band_jobs != before.empty_band_jobs &&
            after.pixels_written == before.pixels_written) {
            TRACE("completed_empty batch=%" PRIu64 " jobs=%" PRIu64
                  " writes=0 no_publication=1\n", d->pair.pairs,
                  after.empty_band_jobs - before.empty_band_jobs);
        }
        gpu_trace(d, off, size, v, 'W', ok);
    }
    qemu_mutex_unlock(&d->mutex);
}

static const MemoryRegionOps gpu_ops = {
    .read = gpu_read, .write = gpu_write, .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 1, .max_access_size = 4 },
    .impl = { .min_access_size = 1, .max_access_size = 4 },
};

void s1_gpu_init(Object *owner, MemoryRegion *sysmem, MemoryRegion *high,
                 MemoryRegion *low, qemu_irq irq)
{
    S1GPU *d = g_new0(S1GPU, 1);
    qemu_mutex_init(&d->mutex);
    d->high = high;
    d->low = low;
    d->irq = irq;
    d->frame = g_malloc(FRAME);
    d->verify = g_malloc(FRAME);
    mc892_osd_core_init(&d->pair.core, gpu_irq, d);
    mc892_osd_set_dmp_memory(&d->pair.core, (MC892DMPMemory){d, gpu_range, gpu_load, gpu_store});
    d->pair.publish = gpu_publish;
    d->pair.complete_empty = gpu_complete_empty;
    d->pair.diagnostic = gpu_diag28_pair;
    assert(!gpu_natural_device);
    gpu_natural_device = d;
    memory_region_init_io(&d->io, owner, &gpu_ops, d, "s1-explore.dmp", MC892_DMP_SIZE);
    memory_region_add_subregion(sysmem, MC892_DMP_BASE, &d->io);
}

/* Isolate panel registers from the paired DMP. Follow the MC892 display
 * model's virtual 48 ms field cadence, without QOM input or manual mode. */
static const uint32_t panel_base[] = {
    MC892_LCD_STATUS, MC892_LCD_SYS_STATUS, MC892_LCD_MODE, MC892_LCD_AUX_BASE
};

typedef struct S1Panel S1Panel;
typedef struct {
    MemoryRegion mr;
    S1Panel *panel;
    uint32_t base;
} S1Port;

struct S1Panel {
    MC892OSD core;
    DeviceState *gic;
    QEMUTimer *timer;
    uint64_t fields;
    S1Port ports[ARRAY_SIZE(panel_base)];
};

static void panel_irq(void *opaque, unsigned id, bool level)
{
    S1Panel *p = opaque;
    assert(id == 196 || id == 232 || id == 233);
    qemu_set_irq(qdev_get_gpio_in(p->gic, id - 32), level);
}

static void panel_schedule(S1Panel *p)
{
    timer_mod(p->timer, qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL) + 48);
}

static void panel_tick(void *opaque)
{
    S1Panel *p = opaque;
    MC892OSD *s = &p->core;
    bool field = !(s->lcd_status & LCD_FIELD);
    mc892_osd_vd_pair(s, field);
    s->external_sync = true;
    s->lcd_sys_status |= LCD_SYS_ACTIVE;
    s->lcd_status = (s->lcd_status & ~LCD_ACTIVE) | (field ? LCD_ACTIVE : 0);
    vd_pulse(s, 196);
    p->fields++;
    if (p->fields <= 4 || !(p->fields % 64)) {
        TRACE("panel field=%" PRIu64 " status=%08x\n", p->fields, s->lcd_status);
    }
    panel_schedule(p);
}

static uint64_t panel_read(void *opaque, hwaddr off, unsigned size)
{
    S1Port *port = opaque;
    uint32_t value = 0;
    mc892_osd_read(&port->panel->core, port->base + off, size, &value);
    return value;
}

static void panel_write(void *opaque, hwaddr off, uint64_t value, unsigned size)
{
    S1Port *port = opaque;
    S1Panel *p = port->panel;
    if (mc892_osd_write(&p->core, port->base + off, size, value) &&
        port->base == MC892_LCD_STATUS && !timer_pending(p->timer) &&
        (p->core.lcd_status & ~(LCD_FIELD | LCD_ACTIVE | LCD_VD_ACK))) {
        TRACE("panel config=%08x\n", p->core.lcd_status);
        panel_schedule(p);
    }
}

static const MemoryRegionOps panel_ops = {
    .read = panel_read, .write = panel_write, .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 1, .max_access_size = 4 },
    .impl = { .min_access_size = 1, .max_access_size = 4 },
};

static void panel_reset(void *opaque)
{
    S1Panel *p = opaque;
    timer_del(p->timer);
    p->fields = 0;
    mc892_osd_reset(&p->core);
}

void s1_fields_init(Object *owner, MemoryRegion *sysmem, DeviceState *gic)
{
    S1Panel *p = g_new0(S1Panel, 1);
    p->gic = gic;
    mc892_osd_core_init(&p->core, panel_irq, p);
    p->timer = timer_new_ms(QEMU_CLOCK_VIRTUAL, panel_tick, p);
    for (unsigned i = 0; i < ARRAY_SIZE(panel_base); i++) {
        S1Port *port = &p->ports[i];
        port->panel = p;
        port->base = panel_base[i];
        memory_region_init_io(&port->mr, owner, &panel_ops, port, "s1-explore.panel",
                              panel_base[i] == MC892_LCD_AUX_BASE ? MC892_LCD_AUX_SIZE : 4);
        memory_region_add_subregion(sysmem, panel_base[i], &port->mr);
    }
    qemu_register_reset(panel_reset, p);
    mc892_vin_init(owner, sysmem, gic, 30);
}
