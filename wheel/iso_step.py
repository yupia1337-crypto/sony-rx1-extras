"""RX1 固定 ISO 单步选择。仅做数值计算，不访问样本或设备。"""

__version__ = "0.02.00"

# 本机类型 5 的菜单固定档，按 WrapperIso 枚举 0x2E..0x49 排列。
# 仅用于输入检查及枚举转换。调用方须提供当前模式的原生有效子集。
FIXED_ISOS = (
    50, 64, 80, 100, 125, 160, 200, 250, 320, 400, 500, 640, 800, 1000,
    1250, 1600, 2000, 2500, 3200, 4000, 5000, 6400, 8000, 10000, 12800,
    16000, 20000, 25600,
)
FIXED_ENUMS = tuple(range(0x2E, 0x2E + len(FIXED_ISOS)))


def _select(current, allowed, steps, domain):
    if type(current) is not int or current not in domain or type(steps) is not int or not steps:
        return current
    if not isinstance(allowed, (list, tuple, range)) or not allowed:
        return current
    if isinstance(allowed, range) and (allowed[0] not in domain or allowed[-1] not in domain):
        return current
    if len(allowed) > len(domain):
        return current
    values = tuple(allowed)
    if any(type(value) is not int or value not in domain for value in values):
        return current
    if current not in values or any(a >= b for a, b in zip(values, values[1:])):
        return current
    index = max(0, min(len(values) - 1, values.index(current) + steps))
    return values[index]


def target_iso(current_iso, allowed, steps, *, multi_frame=False):
    """输入十进制 ISO 数值和严格升序的可用固定档，正格升、负格降。

    AUTO 应传入 0、None 或字符串标记。多帧数值与固定值重叠时传 multi_frame=True。
    当前值或列表无效、处于特殊模式、到达端点继续向外旋转时，原样返回当前值。
    """
    if multi_frame is not False:
        return current_iso
    return _select(current_iso, allowed, steps, FIXED_ISOS)


def target_wrapper_iso(current_enum, allowed_enums, steps):
    """输入和输出均用 WrapperIso 枚举。AUTO、多帧、范围枚举和未知枚举原样保持。"""
    return _select(current_enum, allowed_enums, steps, FIXED_ENUMS)
