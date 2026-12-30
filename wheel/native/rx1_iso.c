#include "rx1_iso.h"

enum {
    WHEEL2 = 0x10000017, WHEEL2_A = 0x1507003A, WHEEL2_B = 0x1507003B,
    ACTION_A = 0x17, ACTION_B = 0x16, EXPOSURE_M = 0x17,
    FIXED_BASE = 0x2E, FIXED_COUNT = 28, COUNT_FIELD = 0x2C,
    WHEEL_SETTING = 0x01070AFD, ORIGINAL_EVENT = 0x12
};

_Static_assert(sizeof(void *) == 4, "This view layout requires 32-bit ARM");

static inline uint32_t field(const void *object, unsigned offset) {
    return *(const uint32_t *)((const uint8_t *)object + offset);
}

static inline void *member(const void *object, unsigned offset) {
    return (void *)(uintptr_t)field(object, offset);
}

static int current_event(void *view, const Rx1Event *e) {
    return field(view, 4) == 0 && e->event_object &&
           member(view, 0x14) == e->event_object &&
           (field(e->event_object, 8) & 0xFFFFu) == 4;
}

/* A view may receive an event from an overlay and retain model control. */
static int foreground(void *view, const Rx1Native *api) {
    const void *manager = member(view, 0x24);
    if (!manager || !api->still_trigger || member(view, 0x20) != api->still_trigger ||
        field(manager, 0x68) != UINT32_MAX || field(manager, 0x74) != UINT32_MAX ||
        ((const uint8_t *)manager)[0x6C] != 0 || field(manager, 0x70) != 4) return 0;
    const uint32_t count = field(manager, 0);
    const uint8_t *slots = member(manager, 0x20);
    /* Defensive bound for the local candidate, not a model specification. */
    if (!slots || !count || count > 128) return 0;
    uint32_t id = field(view, 0x18);
    if (id > 0xFFF || id != field(manager, 0x58)) return 0;
    int found = 0;
    for (uint32_t n = count; n; --n) {
        const void *slot = slots + (n - 1) * 16;
        const void *object = member(slot, 4);
        if (!object) continue;
        if (!found) {
            if (object != view || field(slot, 8) != id) return 0;
            found = 1;
        } else if (object == view || field(slot, 8) == id) return 0;
    }
    return found;
}

static uint32_t adjust(void *view, uint32_t action, const Rx1Event *e,
                       const Rx1Native *api) {
    if (!e || e->still_view_active != 1 || e->no_overlay != 1 ||
        e->shutter_released != 1 || e->camera_idle != 1 || e->fixed_single_frame != 1 ||
        e->physical_key != WHEEL2 ||
        (e->increase_event != WHEEL2_A && e->increase_event != WHEEL2_B) ||
        !e->allowed || (e->allowed >> FIXED_COUNT))
        return 0;
    /* The handle accessory can share an event code. State 8 can share an action. */
    if (!((e->input_event == WHEEL2_A && action == ACTION_A) ||
          (e->input_event == WHEEL2_B && action == ACTION_B)) ||
        !current_event(view, e))
        return 0;
    if (!api->exposure || !api->movie || !api->recall || !api->parameter ||
        !api->get_iso || !api->set_item || !api->inhibited || !api->local_id ||
        !api->read_setting || !api->status || !api->refresh_state ||
        !api->still_vtable || member(view, 0) != api->still_vtable ||
        !member(e->event_object, 0x0C) || !foreground(view, api) ||
        api->local_id(view) != (action == ACTION_A ? 0x0Fu : 0x0Eu))
        return 0;
    const void *source = api->parameter(view, ORIGINAL_EVENT, 1);
    const uint32_t encoded = 0x13000000u + (field(view, 0x18) << 12) +
                             (action == ACTION_A ? 0x0Fu : 0x0Eu);
    if (!source || field(source, 12) != e->input_event || field(e->event_object, 4) != encoded)
        return 0;
    uint32_t stock_function = 0;
    if (api->read_setting(WHEEL_SETTING, &stock_function) != 0 ||
        (stock_function & 0xFFu) != 0) return 0;
    void *remote = member(view, 0x194);
    void *iso = remote ? member(remote, 0x4C) : 0;
    if (!iso) return 0;
    void *settings = member(iso, 0x10);
    void *wrapper = member(iso, 4);
    if (!settings || !wrapper || api->recall(settings, view) ||
        api->exposure(settings, view) != EXPOSURE_M || api->movie(settings, view))
        return 0;

    const void *p = api->parameter(view, COUNT_FIELD, 1);
    uint32_t remaining = p ? field(p, 12) : 1;
    if (!remaining || remaining > INT32_MAX) return 0;
    /* Merged counts can overlap. Never use more events than were observed. */
    if (e->wheel) {
        int32_t balance = e->wheel->balance;
        if (!balance || balance == INT32_MIN || (balance > 0) != (e->input_event == WHEEL2_A))
            return 0;
        uint32_t available = (uint32_t)(balance > 0 ? balance : -balance);
        if (remaining > available) remaining = available;
        e->wheel->balance += balance > 0 ? -(int32_t)remaining : (int32_t)remaining;
    } else if (p) return 0;
    uint32_t current = 0, low = 0, high = 0;
    if (api->get_iso(wrapper, view, &current, &low, &high, 0) < 0)
        return 0;
    const uint32_t origin = current - FIXED_BASE;
    if (origin >= FIXED_COUNT || !(e->allowed & (1u << origin)) ||
        api->inhibited(wrapper, view, current)) return 0;

    /* Walk only the active fixed levels. A merged input submits one request. */
    const int delta = e->input_event == e->increase_event ? 1 : -1;
    uint32_t target = origin;
    for (int i = (int)origin + delta; i >= 0 && i < FIXED_COUNT; i += delta) {
        if (e->allowed & (1u << i)) {
            target = (uint32_t)i;
            if (--remaining == 0) break;
        }
    }
    if (target == origin || !current_event(view, e) || !foreground(view, api) ||
        api->refresh_state(view) != 0 || !rx1_ready(view, api->status) ||
        !current_event(view, e) || !foreground(view, api)) return 0;
    /* Use the native fixed-item conversion and setter, including its inhibit checks. */
    uint32_t menu_id = target + 1;
    return api->set_item(iso, view, menu_id) == 0 ? menu_id : 0;
}

uint32_t rx1_iso_action(void *view, uint32_t action, const Rx1Event *e,
                        const Rx1Native *api) {
    if (!view || !api || !api->stock) return 0;
    uint32_t submitted = adjust(view, action, e, api);
    if (!submitted) {
        if (e && e->wheel && e->physical_key == WHEEL2) e->wheel->balance = 0;
        api->stock(view, action);
    }
    return submitted;
}

void rx1_wheel_note(Rx1Wheel *wheel, uint32_t key, uint32_t raw) {
    if (!wheel) return;
    if (key != WHEEL2 || (raw != WHEEL2_A && raw != WHEEL2_B) ||
        wheel->balance <= -INT32_MAX || wheel->balance >= INT32_MAX) {
        wheel->balance = 0;
        return;
    }
    wheel->balance += raw == WHEEL2_A ? 1 : -1;
}
