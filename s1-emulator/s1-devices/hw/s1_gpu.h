/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
void s1_gpu_init(Object *owner, MemoryRegion *sysmem, MemoryRegion *high,
                 MemoryRegion *low, qemu_irq irq);
void s1_gpu_natural_event(unsigned event);
void s1_fields_init(Object *owner, MemoryRegion *sysmem, DeviceState *gic);
uint64_t s1_tx_read(Object *owner, hwaddr off, unsigned size);
void s1_tx_write(Object *owner, hwaddr off, uint64_t value, unsigned size);
