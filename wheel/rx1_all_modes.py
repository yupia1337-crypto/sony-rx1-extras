"""DSC-RX1 0.05.00. Temporary wheel assignment and native ISO menu ordering.

Only group 1 and the ID fields of the private step menu are writable. Its
normal neighbours are kept in order. Four unsupported items separate the
two automatic modes from both fixed ranges on this specific model.
"""
import json
import os
import struct
from datetime import datetime

if __package__:
    from . import rx1_wheel as old
else:
    import rx1_wheel as old

VERSION = "0.05.00"
ROWS = old.BASE + 0xEB072C
ROW_SIZE = 40
MENU_SIZE = 45 * ROW_SIZE + 12
ORDER = (30, *range(1, 30), 0, 31, 32, 44, *range(33, 44))
IDS = tuple(i for i, value in enumerate(ORDER) if i != value)
KEYS = old.RECORD.pack(*old.ORIGINAL)
ASSIGNED = old.RECORD.pack(*old.TRIAL)
REGIONS = tuple((ROWS + i*ROW_SIZE + 8, struct.pack("<I", i), struct.pack("<I", ORDER[i]))
                for i in IDS) + ((old.PAIR, KEYS, ASSIGNED),)
PRIOR = tuple(before for _, before, _ in REGIONS)
AFTER = tuple(after for _, _, after in REGIONS)
require = old.require


def check_model(cam):
    for key, expected in ((0x01070316, 25), (0x01070AFD, 0), (0x010709B0, 4), (0x003E000B, 1)):
        require(cam.readBackup(key) == bytes([expected]), f"Unexpected RX1 setting {key:#x}")


def inspect(cam, walker):
    pa, enabled, pairs = old.snapshot(cam, walker)
    menu_pa, _ = walker.va2pa(ROWS)
    require(menu_pa == pa + ROWS - old.PAIR, "Step menu and input table not on same page")
    raw = walker.read_va(ROWS, MENU_SIZE)
    require(len(raw) == MENU_SIZE and raw == cam.readMemory(menu_pa + 0x40000000, MENU_SIZE),
            "Step menu readbacks disagree")
    require(struct.unpack_from("<3I", raw, 45 * ROW_SIZE) == (ROWS, 45, 45),
            "Step menu layout changed")
    fields = []
    for i, row in enumerate(struct.iter_unpack("<10I", raw[:-12])):
        require(row == (0, 0, row[2], *([0xFFFFFFFF]*4), 0x200, 0, 0),
                f"Unexpected ISO menu fields at row {i}")
        if i in IDS:
            fields.append(struct.pack("<I", row[2]))
        else:
            require(row[2] == i, f"Unrelated ISO entry changed at row {i}")
    fields.append(old.RECORD.pack(*pairs))
    return pa, enabled, tuple(fields)


def checkpoint(state):
    """Accept only reachable write prefixes including a split USB transfer."""
    if state == AFTER:
        return len(REGIONS)
    for i, (before, after) in enumerate(zip(PRIOR, AFTER)):
        if state[:i] == AFTER[:i] and state[i+1:] == PRIOR[i+1:]:
            if state[i] == before:
                return i
            if any(state[i] == after[:n] + before[n:] for n in range(1, len(after)+1)):
                return i+1
            if i == len(REGIONS)-1:
                # A second interruption may occur during restore of a split pair.
                if any(state[i] == before[:a]+after[a:b]+before[b:]
                       for b in range(1, len(after)+1) for a in range(b)):
                    return i+1
    raise RuntimeError("Unexpected edit in test fields, no overwrite")


def record(pa):
    return dict(model="DSC-RX1", version=VERSION, pa=pa, original=list(old.ORIGINAL),
                trial=list(old.TRIAL), initial_ids=list(range(45)), trial_ids=list(ORDER))


def valid_record(data):
    if not isinstance(data, dict):
        return False
    pa = data.get("pa")
    return (type(pa) is int and 0x80000000 <= pa < 0x85800000 and
            pa % 4096 == old.PAIR % 4096 and
            all(data.get(k) == v for k, v in record(pa).items()))


def archive_reset(cam, walker, path, pa):
    """Reconcile only a previous 0.05.00 trial that the camera has already cleared."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise FileExistsError("Invalid pending trial, not overwritten") from error
    if not valid_record(saved):
        raise FileExistsError("Unrecognized pending trial, not overwritten")
    require(inspect(cam, walker) == (pa, 1, PRIOR), "Original state not stable")
    path.rename(path.with_name(datetime.now().strftime("observed-original-0.05.00-%Y%m%d-%H%M%S-%f.json")))
    print("Earlier trial already cleared by camera. Archived without writes.", flush=True)


def save(path, pa):
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    temp = path.with_name(now.strftime("prepared-%Y%m%d-%H%M%S-%f.json"))
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(dict(record(pa), started=now.isoformat()), stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    # Publish the complete record atomically and never replace another trial.
    os.link(temp, path)
    temp.unlink()


def change(cam, walker, pa, i, current, target):
    address, before, after = REGIONS[i]
    mapped, _ = walker.va2pa(address)
    require(mapped == pa + address - old.PAIR and target in (before, after), "Mapping changed")
    size = len(before)
    require(cam.readMemory(mapped, size) == current and
            cam.readMemory(mapped + 0x40000000, size) == current, "Field changed before write")
    cam.writeMemory(mapped, target)
    require(cam.readMemory(mapped, size) == target and
            cam.readMemory(mapped + 0x40000000, size) == target, "Field readback failed")


def restore(cam, walker, path):
    saved = json.loads(path.read_text(encoding="utf-8"))
    pa, _, state = inspect(cam, walker)
    require(valid_record(saved), "Wrong trial")
    n = checkpoint(state)
    require(not n or saved["pa"] == pa, "RAM mapping changed during trial")
    # Disconnect the new wheel binding first, then return the step menu to stock.
    for i in reversed(range(n)):
        change(cam, walker, pa, i, state[i], PRIOR[i])
    checked, _, state = inspect(cam, walker)
    require(checked == pa and state == PRIOR, "Restore verification failed")
    path.rename(path.with_name(datetime.now().strftime("restored-0.05.00-%Y%m%d-%H%M%S-%f.json")))
    print(f"Restored {n} regions. Both key groups and all 45 menu rows verified original.", flush=True)


def run(cam, walker, action, path):
    if action == "restore":
        return restore(cam, walker, path)
    check_model(cam)
    pa, enabled, state = inspect(cam, walker)
    stage = checkpoint(state)
    print(f"DSC-RX1, group switch={enabled}, trial regions={stage}/{len(REGIONS)}", flush=True)
    if action == "status":
        label = "Original" if state == PRIOR else "Active" if state == AFTER else "Incomplete"
        print(label)
        return "disabled" if state == PRIOR and enabled != 1 else label.lower()
    require(action == "test" and enabled == 1 and state == PRIOR, "Trial preflight failed")
    if path.exists():
        archive_reset(cam, walker, path, pa)
    save(path, pa)
    try:
        require(inspect(cam, walker) == (pa, 1, PRIOR), "Preflight changed")
        for i in range(len(IDS)):
            change(cam, walker, pa, i, PRIOR[i], AFTER[i])
        require(inspect(cam, walker) == (pa, 1, AFTER[:-1]+(KEYS,)), "Menu not ready")
        change(cam, walker, pa, len(IDS), KEYS, ASSIGNED)
        require(inspect(cam, walker) == (pa, 1, AFTER), "Trial readback failed")
    except BaseException:
        print("Trial incomplete. Checking restore now.", flush=True)
        restore(cam, walker, path)
        raise
    print("Readbacks agree. 14 ISO IDs and two wheel pairs updated. Group 2 unchanged.", flush=True)
