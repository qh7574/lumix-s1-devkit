/*
 * QEMU machine-model adapter for the raw S1 electrical input bank.
 *
 * This file is included after S5RTOSMachineState is defined. Each QOM source
 * is independently readable and writable. Set a numeric source value to
 * enable that override; UINT32_MAX disables it while retaining its value.
 * Values are sampled only by the existing natural ADC conversion or GPIO
 * read path. No guest execution, interrupt, or timer is created here.
 */

typedef struct S5BodyInputProperty {
    bool gpio;
    unsigned bank;
    unsigned channel;
    uint32_t address;
} S5BodyInputProperty;

static S5BodyInputProperty s5_body_input_adc_properties[
    S1_BODY_INPUT_ADC_BANKS * S1_BODY_INPUT_ADC_CHANNELS_MAX];
static S5BodyInputProperty s5_body_input_gpio_properties[
    S1_BODY_INPUT_GPIO_PADS];
static char s5_body_input_adc_names[
    S1_BODY_INPUT_ADC_BANKS * S1_BODY_INPUT_ADC_CHANNELS_MAX][40];
static char s5_body_input_gpio_names[S1_BODY_INPUT_GPIO_PADS][48];

static void s5_body_input_property_get(Object *obj, Visitor *visitor,
                                       const char *name, void *opaque,
                                       Error **errp)
{
    const S5BodyInputProperty *property = opaque;
    S5RTOSMachineState *s = S5_RTOS_MACHINE(obj);
    bool enabled;
    uint16_t adc_value;
    unsigned gpio_value;
    uint32_t value;

    if (property->gpio) {
        if (!s1_body_input_gpio_get(&s->s1_body_inputs, property->address,
                                    &enabled, &gpio_value)) {
            error_setg(errp, "invalid S1 body GPIO property");
            return;
        }
        value = enabled ? gpio_value : UINT32_MAX;
    } else {
        if (!s1_body_input_adc_get(&s->s1_body_inputs, property->bank,
                                   property->channel, &enabled, &adc_value)) {
            error_setg(errp, "invalid S1 body ADC property");
            return;
        }
        value = enabled ? adc_value : UINT32_MAX;
    }
    visit_type_uint32(visitor, name, &value, errp);
}

static void s5_body_input_property_set(Object *obj, Visitor *visitor,
                                       const char *name, void *opaque,
                                       Error **errp)
{
    const S5BodyInputProperty *property = opaque;
    S5RTOSMachineState *s = S5_RTOS_MACHINE(obj);
    uint32_t value;
    bool ok;

    if (!visit_type_uint32(visitor, name, &value, errp)) {
        return;
    }
    if (value == UINT32_MAX) {
        ok = property->gpio ?
            s1_body_input_gpio_release(&s->s1_body_inputs, property->address) :
            s1_body_input_adc_release(&s->s1_body_inputs, property->bank,
                                      property->channel);
    } else if (property->gpio) {
        ok = s1_body_input_gpio_set(&s->s1_body_inputs, property->address,
                                    value) &&
             s1_body_input_gpio_enable(&s->s1_body_inputs,
                                       property->address, true);
    } else {
        ok = s1_body_input_adc_set(&s->s1_body_inputs, property->bank,
                                   property->channel, value) &&
             s1_body_input_adc_enable(&s->s1_body_inputs, property->bank,
                                      property->channel, true);
    }
    if (!ok) {
        error_setg(errp, property->gpio ?
                   "S1 GPIO value must be 0, 1, or UINT32_MAX" :
                   "S1 ADC value must be 0..4095 or UINT32_MAX");
    }
}

static void s5_body_input_init(S5RTOSMachineState *s)
{
    s1_body_input_init(&s->s1_body_inputs);
}

static void s5_body_input_register_properties(ObjectClass *oc)
{
    unsigned bank, channel, index = 0;

    for (bank = 0; bank < S1_BODY_INPUT_ADC_BANKS; bank++) {
        for (channel = 0;
             channel < s1_body_input_adc_channel_count(bank);
             channel++) {
            S5BodyInputProperty *property =
                &s5_body_input_adc_properties[index];

            property->gpio = false;
            property->bank = bank;
            property->channel = channel;
            snprintf(s5_body_input_adc_names[index],
                     sizeof(s5_body_input_adc_names[index]),
                     "s1-input-adc-b%u-c%u", bank, channel);
            object_class_property_add(oc, s5_body_input_adc_names[index],
                                      "uint32", s5_body_input_property_get,
                                      s5_body_input_property_set, NULL,
                                      property);
            index++;
        }
    }

    for (index = 0; index < S1_BODY_INPUT_GPIO_PADS; index++) {
        S5BodyInputProperty *property =
            &s5_body_input_gpio_properties[index];

        property->gpio = true;
        property->address = s1_body_input_gpio_addresses[index];
        snprintf(s5_body_input_gpio_names[index],
                 sizeof(s5_body_input_gpio_names[index]),
                 "s1-input-gpio-%08x-bit4", property->address);
        object_class_property_add(oc, s5_body_input_gpio_names[index],
                                  "uint32", s5_body_input_property_get,
                                  s5_body_input_property_set, NULL, property);
    }
}

static uint32_t s5_body_input_adc_sample(S5RTOSMachineState *s,
                                         unsigned bank, unsigned channel,
                                         uint32_t legacy_value)
{
    return s1_body_input_adc_sample(&s->s1_body_inputs, bank, channel,
                                    legacy_value);
}

static bool s5_body_input_gpio_read(S5RTOSMachineState *s, hwaddr offset,
                                    unsigned size, uint64_t legacy_value,
                                    uint64_t *result)
{
    uint32_t physical_address, value;

    if (!result || offset > UINT32_MAX - UINT32_C(0x70000000) ||
        legacy_value > UINT32_MAX) {
        return false;
    }
    physical_address = (uint32_t)offset + UINT32_C(0x70000000);
    if (!s1_body_input_gpio_read(&s->s1_body_inputs, physical_address, size,
                                 (uint32_t)legacy_value, &value)) {
        return false;
    }
    *result = value;
    return true;
}
