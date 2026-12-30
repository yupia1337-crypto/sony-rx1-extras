/* DSC-RX1 0.04.00. Read-only, synchronous still-view event adapter. */
#ifndef RX1_VIEW_H
#define RX1_VIEW_H

#include "rx1_iso.h"

/* Call inside the current action with a separate writable out object.
 * 1 identifies a matching local, unmerged unit input in M at a fixed ISO.
 * This is a partial snapshot. The caller must independently establish
 * physical_key, increase_event, allowed, shutter_released and camera_idle.
 * Those fields and wheel stay zero. Never retain event_object after return
 * from the native dispatch. On rejection all output fields are zero. */
int rx1_view_event(void *view, uint32_t action, const Rx1Native *api, Rx1Event *out);

#endif
