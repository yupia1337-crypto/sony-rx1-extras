/* DSC-RX1 0.03.00. Read-only UI status for one wheel event. */
#ifndef RX1_STATUS_H
#define RX1_STATUS_H

#include <stdint.h>

/* Native callbacks in ARM table order. Constructors return their input address.
 * add takes ownership of a fresh number. get returns a borrowed parameter.
 * model_info is the current still view's resolved getModelInfo method. */
typedef struct {
    void *(*list_init)(void *list);
    void (*list_destroy)(void *list);
    void *(*allocate)(uint32_t bytes);
    void *(*number_init)(void *storage, uint32_t value);
    void (*add)(void *list, uint32_t key, void *number);
    const void *(*get)(const void *list, uint32_t key, uint32_t type);
    int (*input_status)(void *out, const void *in);
    int (*model_info)(void *view, const char *alias, int request,
                      void *out, const void *in);
    void (*deallocate)(void *storage); /* Only before add on construction failure. */
} Rx1StatusApi;

/* Returns 1 only on four successful, typed reads confirming idle and released. */
int rx1_ready(void *view, const Rx1StatusApi *s);

#endif
