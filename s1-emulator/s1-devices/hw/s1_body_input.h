/*
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 * Pure electrical input overrides for the S1/S5 menu machine.  This small
 * header is intended to be embedded by the machine model; it performs no
 * MMIO, guest-memory writes, IRQ delivery, or timing work.  Overrides become
 * observable only when integration code handles a natural guest read.  Pad
 * addresses are electrical coordinates and deliberately carry no guessed
 * physical control labels.
 */
#ifndef S1_BODY_INPUT_H
#define S1_BODY_INPUT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define S1_BODY_INPUT_ADC_BANKS 3
#define S1_BODY_INPUT_ADC_CHANNELS_MAX 12
#define S1_BODY_INPUT_GPIO_PADS 27
#define S1_BODY_INPUT_ADC_MAX 0x0fffU

typedef struct S1BodyInputADCOverride {
    uint16_t value;
    bool enabled;
} S1BodyInputADCOverride;

typedef struct S1BodyInputGPIOOverride {
    uint32_t address;
    uint8_t value;
    bool enabled;
} S1BodyInputGPIOOverride;

typedef struct S1BodyInput {
    S1BodyInputADCOverride adc[S1_BODY_INPUT_ADC_BANKS]
                               [S1_BODY_INPUT_ADC_CHANNELS_MAX];
    S1BodyInputGPIOOverride gpio[S1_BODY_INPUT_GPIO_PADS];
} S1BodyInput;

/* Exact electrical allowlist: GPIO_PADS, rotary gate/phase pairs, and the two
 * startup GPIOs used by s5_menu_adc.c.  No physical labels are implied. */
static const uint32_t s1_body_input_gpio_addresses[S1_BODY_INPUT_GPIO_PADS] = {
    0x7f081c2cU, 0x7f081c4cU, 0x7f081000U, 0x7f081038U,
    0x7f08103cU, 0x7f08106cU, 0x7f08004cU, 0x7f082c3cU,
    0x7f080004U, 0x7f080068U, 0x7f08040cU, 0x7f08104cU,
    0x7f081808U, 0x7f082000U, 0x7f082050U, 0x7f082814U,
    0x7f082004U,
    0x7f083020U, 0x7f08281cU,
    0x7f080028U, 0x7f08002cU,
    0x7f080050U, 0x7f08203cU,
    0x7f081054U, 0x7f080030U,
    0x7f080094U, 0x7f080410U,
};

static inline unsigned s1_body_input_adc_channel_count(unsigned bank)
{
    static const unsigned counts[S1_BODY_INPUT_ADC_BANKS] = { 12, 7, 4 };
    return bank < S1_BODY_INPUT_ADC_BANKS ? counts[bank] : 0;
}

static inline bool s1_body_input_adc_index_valid(unsigned bank,
                                                  unsigned channel)
{
    return channel < s1_body_input_adc_channel_count(bank);
}

static inline void s1_body_input_init(S1BodyInput *input)
{
    unsigned bank, channel, pad;

    if (!input) {
        return;
    }
    for (bank = 0; bank < S1_BODY_INPUT_ADC_BANKS; bank++) {
        for (channel = 0; channel < S1_BODY_INPUT_ADC_CHANNELS_MAX; channel++) {
            input->adc[bank][channel].value = 0;
            input->adc[bank][channel].enabled = false;
        }
    }
    for (pad = 0; pad < S1_BODY_INPUT_GPIO_PADS; pad++) {
        input->gpio[pad].address = s1_body_input_gpio_addresses[pad];
        input->gpio[pad].value = 0;
        input->gpio[pad].enabled = false;
    }
}

static inline bool s1_body_input_adc_set(S1BodyInput *input, unsigned bank,
                                          unsigned channel, uint32_t value)
{
    if (!input || !s1_body_input_adc_index_valid(bank, channel) ||
        value > S1_BODY_INPUT_ADC_MAX) {
        return false;
    }
    input->adc[bank][channel].value = (uint16_t)value;
    return true;
}

/* QOM raw properties can compose set()+enable(true) for an explicit value,
 * and release() for UINT32_MAX.  Keeping these operations separate lets
 * callers inspect or stage a value without silently enabling the override. */

static inline bool s1_body_input_adc_enable(S1BodyInput *input, unsigned bank,
                                             unsigned channel, bool enabled)
{
    if (!input || !s1_body_input_adc_index_valid(bank, channel)) {
        return false;
    }
    input->adc[bank][channel].enabled = enabled;
    return true;
}

static inline bool s1_body_input_adc_get(const S1BodyInput *input,
                                          unsigned bank, unsigned channel,
                                          bool *enabled, uint16_t *value)
{
    if (!input || !enabled || !value ||
        !s1_body_input_adc_index_valid(bank, channel)) {
        return false;
    }
    *enabled = input->adc[bank][channel].enabled;
    *value = input->adc[bank][channel].value;
    return true;
}

/* clear disables and zeros the stored value; release only disables, retaining
 * it for inspection/re-enable.  Neither operation chooses an electrical
 * neutral value. */
static inline bool s1_body_input_adc_release(S1BodyInput *input, unsigned bank,
                                              unsigned channel)
{
    return s1_body_input_adc_enable(input, bank, channel, false);
}

static inline bool s1_body_input_adc_clear(S1BodyInput *input, unsigned bank,
                                            unsigned channel)
{
    if (!input || !s1_body_input_adc_index_valid(bank, channel)) {
        return false;
    }
    input->adc[bank][channel].enabled = false;
    input->adc[bank][channel].value = 0;
    return true;
}

static inline uint32_t s1_body_input_adc_sample(const S1BodyInput *input,
                                                 unsigned bank,
                                                 unsigned channel,
                                                 uint32_t legacy_value)
{
    if (input && s1_body_input_adc_index_valid(bank, channel) &&
        input->adc[bank][channel].enabled) {
        return input->adc[bank][channel].value;
    }
    return legacy_value;
}

static inline int s1_body_input_gpio_index(uint32_t address)
{
    uint32_t aligned = address & ~UINT32_C(3);
    unsigned i;

    for (i = 0; i < S1_BODY_INPUT_GPIO_PADS; i++) {
        if (s1_body_input_gpio_addresses[i] == aligned) {
            return (int)i;
        }
    }
    return -1;
}

static inline bool s1_body_input_gpio_set(S1BodyInput *input,
                                          uint32_t address, unsigned value)
{
    int index;

    if (!input || (value != 0 && value != 1)) {
        return false;
    }
    index = s1_body_input_gpio_index(address);
    if (index < 0) {
        return false;
    }
    input->gpio[index].value = (uint8_t)value;
    return true;
}

static inline bool s1_body_input_gpio_enable(S1BodyInput *input,
                                             uint32_t address, bool enabled)
{
    int index;

    if (!input) {
        return false;
    }
    index = s1_body_input_gpio_index(address);
    if (index < 0) {
        return false;
    }
    input->gpio[index].enabled = enabled;
    return true;
}

static inline bool s1_body_input_gpio_get(const S1BodyInput *input,
                                           uint32_t address, bool *enabled,
                                           unsigned *value)
{
    int index;

    if (!input || !enabled || !value) {
        return false;
    }
    index = s1_body_input_gpio_index(address);
    if (index < 0) {
        return false;
    }
    *enabled = input->gpio[index].enabled;
    *value = input->gpio[index].value;
    return true;
}

static inline bool s1_body_input_gpio_release(S1BodyInput *input,
                                               uint32_t address)
{
    return s1_body_input_gpio_enable(input, address, false);
}

static inline bool s1_body_input_gpio_clear(S1BodyInput *input,
                                             uint32_t address)
{
    int index;

    if (!input) {
        return false;
    }
    index = s1_body_input_gpio_index(address);
    if (index < 0) {
        return false;
    }
    input->gpio[index].enabled = false;
    input->gpio[index].value = 0;
    return true;
}

/* Replace only physical word bit 4 when the transaction includes it.  The
 * caller supplies the legacy transaction value so all unrelated bits remain
 * exactly as the existing model produced them.  Valid transactions are 1, 2,
 * or 4 bytes wholly contained in one little-endian 32-bit word. */
static inline bool s1_body_input_gpio_read(const S1BodyInput *input,
                                            uint32_t address, unsigned size,
                                            uint32_t legacy_value,
                                            uint32_t *result)
{
    int index;
    unsigned lane;
    uint32_t mask;
    uint32_t bit4;

    if (!input || !result || (size != 1 && size != 2 && size != 4)) {
        return false;
    }
    lane = address & 3U;
    if (lane + size > 4) {
        return false;
    }
    index = s1_body_input_gpio_index(address);
    if (index < 0 || !input->gpio[index].enabled || lane != 0) {
        return false;
    }
    mask = size == 4 ? UINT32_MAX : ((UINT32_C(1) << (size * 8)) - 1);
    bit4 = UINT32_C(1) << 4;
    *result = (legacy_value & mask & ~bit4) |
              (input->gpio[index].value ? bit4 : 0);
    return true;
}

static inline void s1_body_input_release_all(S1BodyInput *input)
{
    unsigned bank, channel, pad;

    if (!input) {
        return;
    }
    for (bank = 0; bank < S1_BODY_INPUT_ADC_BANKS; bank++) {
        for (channel = 0; channel < s1_body_input_adc_channel_count(bank);
             channel++) {
            input->adc[bank][channel].enabled = false;
        }
    }
    for (pad = 0; pad < S1_BODY_INPUT_GPIO_PADS; pad++) {
        input->gpio[pad].enabled = false;
    }
}

static inline void s1_body_input_clear_all(S1BodyInput *input)
{
    if (!input) {
        return;
    }
    s1_body_input_init(input);
}

#endif /* S1_BODY_INPUT_H */
