/* DSC-RX1 0.03.00. Query the original services without UI fallback values. */
#include "rx1_status.h"

enum {
    NUMBER = 1, BOOLEAN = 5, NUMBER_BYTES = 16,
    INPUT_KEY = 0x17005003, INPUT_VALID = 0x17005004,
    INPUT_STATE = 0x17005008, INPUT_SELECTOR = 0x1700500C,
    BUTTON = 2, RELEASED = 1, LOCK = 0x15010020, CAP = 0x15010030
};

/* Native ParamList storage. Only the callbacks access its contents. */
typedef struct { uint32_t words[2]; } StatusList;

static const uint32_t *parameter(const Rx1StatusApi *s, const StatusList *list,
                                 uint32_t key, uint32_t type) {
    const uint32_t *p = s->get(list, key, type);
    return p && p[1] == type && p[2] == key ? p : 0;
}

static int add_number(const Rx1StatusApi *s, StatusList *in,
                      uint32_t key, uint32_t value) {
    void *storage = s->allocate(NUMBER_BYTES);
    if (!storage) return 0;
    if (s->number_init(storage, value) != storage) {
        s->deallocate(storage);
        return 0;
    }
    /* Each key is new. The list owns the parameter even if readback fails. */
    s->add(in, key, storage);
    const uint32_t *p = parameter(s, in, key, NUMBER);
    return p == storage && p[3] == value;
}

static int released(const Rx1StatusApi *s, uint32_t key) {
    StatusList out, in;
    int ok = 0;
    if (s->list_init(&out) != &out) return 0;
    if (s->list_init(&in) == &in) {
        if (add_number(s, &in, INPUT_KEY, key) &&
            add_number(s, &in, INPUT_SELECTOR, BUTTON) &&
            s->input_status(&out, &in) == 1) {
            const uint32_t *valid = parameter(s, &out, INPUT_VALID, BOOLEAN);
            const uint32_t *state = parameter(s, &out, INPUT_STATE, NUMBER);
            ok = valid && *(const uint8_t *)(valid + 3) == 1 &&
                 state && state[3] == RELEASED;
        }
        s->list_destroy(&in);
    }
    s->list_destroy(&out);
    return ok;
}

static int model_idle(void *view, const Rx1StatusApi *s, char model,
                      int request, uint32_t key) {
    const char alias[] = {'@', 'M', '0', '0', model, '\0'};
    StatusList out;
    int ok = 0;
    if (s->list_init(&out) != &out) return 0;
    if (s->model_info(view, alias, request, &out, 0) == 1) {
        const uint32_t *state = parameter(s, &out, key, NUMBER);
        ok = state && state[3] == 0;
    }
    s->list_destroy(&out);
    return ok;
}

int rx1_ready(void *view, const Rx1StatusApi *s) {
    if (!view || !s || !s->list_init || !s->list_destroy || !s->allocate ||
        !s->number_init || !s->add || !s->get || !s->input_status ||
        !s->model_info || !s->deallocate) return 0;

    return model_idle(view, s, 'F', 0x0E, 0x13D) &&
           model_idle(view, s, 'B', 0x6D, 0x2F3) &&
           released(s, LOCK) && released(s, CAP);
}
