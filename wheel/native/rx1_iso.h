/* DSC-RX1 0.03.00. Local ARM integration candidate. */
#ifndef RX1_ISO_H
#define RX1_ISO_H
#include <stdint.h>
#include "rx1_status.h"

/* Scope one counter to one uninterrupted still-view queue. Feed it once
 * per physical source event before coalescing. Clear on a context change,
 * an empty queue, or lost provenance. All operations must be serialized. */
typedef struct { int32_t balance; } Rx1Wheel;
void rx1_wheel_note(Rx1Wheel *wheel, uint32_t key, uint32_t raw);

/* Fresh, per-event information from the active UI. Zero/unknown is ineligible.
 * The wheel belongs to the current dispatch group only. */
typedef struct {
    uint32_t still_view_active;
    uint32_t no_overlay;
    uint32_t shutter_released;
    uint32_t camera_idle;
    uint32_t fixed_single_frame;
    uint32_t physical_key;
    uint32_t input_event;
    uint32_t increase_event; /* verified mapping required, 0 disables */
    uint32_t allowed;        /* bit 0 = ISO 50, bit 27 = 25600 */
    const void *event_object; /* current event only, reject stale snapshots */
    Rx1Wheel *wheel;
} Rx1Event;

/* Native callbacks supplied by the caller. No device transport or installer. */
typedef struct {
    int (*exposure)(void *settings, void *view);
    int (*movie)(void *settings, void *view);
    int (*recall)(void *settings, void *view);
    const void *(*parameter)(void *view, uint32_t field, uint32_t type);
    int (*get_iso)(void *wrapper, void *view, uint32_t *current,
                   uint32_t *low, uint32_t *high, uint32_t selector);
    int (*set_item)(void *iso, void *view, uint32_t menu_id);
    int (*inhibited)(void *wrapper, void *view, uint32_t iso_enum);
    uint32_t (*local_id)(void *view);
    const void *still_vtable;
    void (*stock)(void *view, uint32_t action);
    int (*read_setting)(int id, void *value);
    const Rx1StatusApi *status;
    int (*refresh_state)(void *view);
    const void *still_trigger;
} Rx1Native;

/* Return value for the host: submitted fixed menu ID, or 0 after forwarding
 * to the original action once. Invoke only on the still-view UI thread with
 * the unmodified stock callback. A submitted value is not a readback. */
uint32_t rx1_iso_action(void *view, uint32_t action, const Rx1Event *event,
                        const Rx1Native *native);
#endif
