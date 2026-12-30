"""DSC-RX1 0.04.00. Group-1 wheel model used by in-memory tests."""
import json
import os
import struct
from datetime import datetime

BASE = 0x40044000
FIRST = BASE + 0xEB04B8
SECOND = FIRST + 0x100
PAIR = FIRST + 8
KEYS = (0x15010132, 0x15010131, 0x15010202, 0x15010201, 0x15010142, 0x15010141)
IDENTITY = tuple(n for key in KEYS for n in (key, key))
ORIGINAL = IDENTITY[2:6]
TRIAL = (0x1507003A, 0x150800A2, 0x1507003B, 0x15080092)
RECORD = struct.Struct("<4I")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def snapshot(cam, walker):
    def read(address, count):
        return struct.unpack("<%dI" % count, walker.read_va(address, 4 * count))

    require(read(BASE + 0xE8A3F8, 1) == (BASE + 0xEB03D8,), "Unexpected input configuration")
    require(read(BASE + 0xE88664, 3) == (BASE + 0xFBC65C, BASE + 0xFBC660,
                                         BASE + 0xFBC62E), "Unexpected input globals")
    active = (read(BASE + 0xFBC62C, 1)[0] >> 16) & 255
    require(read(BASE + 0xFBC65C, 2) == (2, BASE + 0xEB0614), "Unexpected conversion mode")
    require(read(BASE + 0xEB0614, 2) == (FIRST + 48, SECOND + 48), "Unexpected conversion groups")
    pa, _ = walker.va2pa(PAIR)
    require(pa is not None and 0x80000000 <= pa < 0x85800000 and
            pa % 4096 == PAIR % 4096, "Invalid key table mapping")
    for address in (FIRST, SECOND):
        words = read(address, 14)
        physical, _ = walker.va2pa(address)
        require(physical == pa + address - PAIR, "Inconsistent key table mapping")
        require(cam.readMemory(physical + 0x40000000, 56) == struct.pack("<14I", *words),
                "Key table readbacks disagree")
        require(words[12:] == (address, 6), "Unexpected key table layout")
        if address == SECOND:
            require(words[:12] == IDENTITY, "Second group changed")
        else:
            require(words[:2] == IDENTITY[:2] and words[6:12] == IDENTITY[6:],
                    "Other group-1 keys changed")
            pairs = words[2:6]
    return pa, active, pairs


def journal(path, pa):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        json.dump(dict(model="DSC-RX1", version="0.04.00", started=datetime.now().isoformat(),
                       pa=pa, original=ORIGINAL, trial=TRIAL), output, indent=2)
        output.flush()
        os.fsync(output.fileno())


def revert(cam, walker, path):
    prior = json.loads(path.read_text("utf-8"))
    pa, _, pairs = snapshot(cam, walker)
    require(prior.get("model") == "DSC-RX1" and prior.get("version") == "0.04.00" and
            prior.get("original") == list(ORIGINAL) and prior.get("trial") == list(TRIAL),
            "Unexpected trial record")
    if pairs != ORIGINAL:
        require(pa == prior["pa"], "Mapping changed since trial")
        # A transfer interrupted inside the two records can leave a partial prefix.
        before, after = RECORD.pack(*ORIGINAL), RECORD.pack(*TRIAL)
        require(all(n in (a, b) for n, a, b in zip(RECORD.pack(*pairs), before, after)),
                "Refusing to overwrite unrelated changes")
        cam.writeMemory(pa, before)
        print("Restored group 1, two pairs only", flush=True)
    else:
        print("Both groups already original, no write", flush=True)
    restored, _, pairs = snapshot(cam, walker)
    require((restored, pairs) == (pa, ORIGINAL), "Restore verification failed")
    path.rename(path.with_name(datetime.now().strftime("restored-%Y%m%d-%H%M%S-%f.json")))
    print("Verified original groups 1 and 2 on both read paths", flush=True)


def run(cam, walker, action, path):
    if action == "restore":
        return revert(cam, walker, path)
    pa, active, pairs = snapshot(cam, walker)
    state = "original" if pairs == ORIGINAL else "trial" if pairs == TRIAL else "unknown"
    print(f"Conversion enabled={active}, group 1={state}, group 2=original", flush=True)
    if action == "status":
        return
    require(action == "test-m400" and active == 1 and pairs == ORIGINAL, "Test preflight failed")
    journal(path, pa)
    require(snapshot(cam, walker) == (pa, 1, ORIGINAL), "Table changed before test")
    try:
        cam.writeMemory(pa, RECORD.pack(*TRIAL))
        require(snapshot(cam, walker) == (pa, 1, TRIAL), "Test write verification failed")
    except BaseException:
        print("Write not confirmed, checking for rollback", flush=True)
        revert(cam, walker, path)
        raise
    print("Verified two trial pairs on both read paths, restore required after M test", flush=True)
