/* DSC-RX1 0.04.00. No settings writes, dispatch, allocation or saved state. */
#include "rx1_view.h"

_Static_assert(sizeof(void *) == 4, "RX1 uses 32-bit view objects");

enum {
    ACTION_A = 0x17, ACTION_B = 0x16, RAW_A = 0x1507003A, RAW_B = 0x1507003B,
    SOURCE = 0x12, MAGNITUDE = 0x1B, MERGED = 0x2C, NUMBER = 1,
    MODE_M = 0x17, FIXED_FIRST = 0x2E, FIXED_LAST = 0x49
};

static uint32_t word(const void *p, unsigned offset) {
    return *(const uint32_t *)((const uint8_t *)p + offset);
}

static void *pointer(const void *p, unsigned offset) {
    return (void *)(uintptr_t)word(p, offset);
}

static int number_is(void *view, const Rx1Native *api, uint32_t key, uint32_t value) {
    const void *p = api->parameter(view, key, NUMBER);
    return p && word(p, 4) == NUMBER && word(p, 8) == key && word(p, 12) == value;
}

/* A higher view can pass the event down. Read only through the first
 * occupied slot. rx1_iso_action checks uniqueness and revalidates at use. */
static int on_top(void *view, uint32_t id) {
    const void *m = pointer(view, 0x24);
    if (!m || word(m, 0x58) != id || word(m, 0x68) != UINT32_MAX ||
        ((const uint8_t *)m)[0x6C] || word(m, 0x70) != 4 ||
        word(m, 0x74) != UINT32_MAX) return 0;
    const uint8_t *slots = pointer(m, 0x20);
    uint32_t n = word(m, 0);
    if (!slots || n > 128) return 0;
    while (n) {
        const void *slot = slots + 16 * --n;
        const void *object = pointer(slot, 4);
        if (object) return object == view && word(slot, 8) == id;
    }
    return 0;
}

static int fixed_m(void *view, const Rx1Native *api) {
    void *remote = pointer(view, 0x194);
    void *iso = remote ? pointer(remote, 0x4C) : 0;
    if (!iso) return 0;
    void *settings = pointer(iso, 0x10);
    void *wrapper = pointer(iso, 4);
    if (!wrapper || !settings || api->recall(settings, view) ||
        api->exposure(settings, view) != MODE_M || api->movie(settings, view)) return 0;
    uint32_t current = 0, low = 0, high = 0;
    return api->get_iso(wrapper, view, &current, &low, &high, 0) >= 0 &&
           current >= FIXED_FIRST && current <= FIXED_LAST;
}

int rx1_view_event(void *view, uint32_t action, const Rx1Native *api, Rx1Event *out) {
    if (!out) return 0;
    /* Keep this freestanding ARM unit independent of __aeabi_memclr4. */
    for (unsigned i = 0; i < sizeof *out; ++i) ((uint8_t *)out)[i] = 0;
    if (!view || !api || (action != ACTION_A && action != ACTION_B) ||
        !api->still_vtable || !api->still_trigger || !api->parameter || !api->local_id ||
        !api->recall || !api->exposure || !api->movie || !api->get_iso ||
        pointer(view, 0) != api->still_vtable || word(view, 4) != 0 ||
        pointer(view, 0x20) != api->still_trigger) return 0;

    const uint8_t *event = pointer(view, 0x14);
    const uint32_t id = word(view, 0x18);
    const uint32_t local = action == ACTION_A ? 0x0Fu : 0x0Eu;
    const uint32_t raw = action == ACTION_A ? RAW_A : RAW_B;
    if (!event || id > 0xFFF || event[8] != 4 || event[9] != 0 ||
        !pointer(event, 0x0C) || word(event, 4) != 0x13000000u + (id << 12) + local ||
        api->local_id(view) != local || !number_is(view, api, SOURCE, raw) ||
        !number_is(view, api, MAGNITUDE, 1) || api->parameter(view, MERGED, NUMBER))
        return 0;

    /* Never infer the physical control from 3A/3B. A grip alias shares them.
     * Reject event replacement or a state change during the read callbacks. */
    if (!fixed_m(view, api) || pointer(view, 0x14) != event ||
        pointer(view, 0) != api->still_vtable || word(view, 4) != 0 ||
        word(view, 0x18) != id || pointer(view, 0x20) != api->still_trigger ||
        event[8] != 4 || event[9] != 0 || !on_top(view, id)) return 0;
    out->still_view_active = 1;
    out->no_overlay = 1;
    out->fixed_single_frame = 1;
    out->input_event = raw;
    out->event_object = event;
    return 1;
}
