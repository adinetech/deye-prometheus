"""
decoders.py — Low-level register value decoders for Deye inverters.

Rules reference (from home_assistant_solarman by StephanJoubert):
  1 = unsigned 16-bit raw
  2 = signed 16-bit
  3 = unsigned 32-bit (two registers: lo, hi)
  4 = signed 32-bit   (two registers: lo, hi)
  5 = string (skip for Prometheus gauges — returns None)
  6 = bitwise OR across multiple registers
  9 = same as rule 1 (used for time-of-use time slots)
"""


def s16(v: int) -> int:
    """Interpret a raw 16-bit register value as a signed integer."""
    return v - 65536 if v > 32767 else v


def s32(lo: int, hi: int) -> int:
    """Interpret two 16-bit registers as a signed 32-bit integer."""
    val = (hi << 16) | lo
    return val - 4_294_967_296 if val > 2_147_483_647 else val


def u32(lo: int, hi: int) -> int:
    """Interpret two 16-bit registers as an unsigned 32-bit integer."""
    return (hi << 16) | lo


def decode_ascii(regs: dict, registers: list[int]) -> str:
    """Decode big-endian 2-ASCII-chars-per-register strings (e.g. inverter serial)."""
    chars: list[str] = []
    for r in registers:
        v = regs.get(r, 0)
        hi, lo = (v >> 8) & 0xFF, v & 0xFF
        for b in (hi, lo):
            if 32 <= b <= 126:
                chars.append(chr(b))
    return "".join(chars).strip()


def decode_rtc(regs: dict) -> str | None:
    """Decode Deye RTC registers 0x0016 (YY/MM), 0x0017 (DD/HH), 0x0018 (mm/ss)."""
    r16 = regs.get(0x0016)
    r17 = regs.get(0x0017)
    r18 = regs.get(0x0018)
    if not (r16 and r17):
        return None
    yr = 2000 + ((r16 >> 8) & 0xFF)
    mo = r16 & 0xFF
    dy = (r17 >> 8) & 0xFF
    hr = r17 & 0xFF
    mi = (r18 >> 8) & 0xFF if r18 is not None else 0
    sc = r18 & 0xFF if r18 is not None else 0
    if not (1 <= mo <= 12 and 1 <= dy <= 31 and hr <= 23 and mi <= 59 and sc <= 59):
        return None
    return f"{yr:04d}-{mo:02d}-{dy:02d} {hr:02d}:{mi:02d}:{sc:02d}"


def decode(param: dict, regs: dict) -> float | None:
    """
    Decode one parameter from a register snapshot.

    Args:
        param: A parameter definition dict (name, rule, registers, scale, offset, mask, shift, isstr).
        regs:  Dict mapping register address (int) -> raw value (int).

    Returns:
        Decoded float value, or None if the param is a string/unsupported type.
    """
    if param.get("isstr", False) or param.get("rule", 1) == 5:
        return None

    rule      = param.get("rule", 1)
    scale     = param.get("scale", 1)
    offset    = param.get("offset", 0)
    mask      = param.get("mask", None)
    shift     = param.get("shift", 0)
    registers = param["registers"]

    if rule == 1:
        val = regs.get(registers[0], 0)
    elif rule == 2:
        val = s16(regs.get(registers[0], 0))
    elif rule == 3:
        val = u32(regs.get(registers[0], 0), regs.get(registers[1], 0))
    elif rule == 4:
        val = s32(regs.get(registers[0], 0), regs.get(registers[1], 0))
    elif rule == 6:
        val = 0
        for r in registers:
            val |= regs.get(r, 0)
    elif rule == 9:
        val = regs.get(registers[0], 0)
    else:
        return None

    if mask is not None:
        val = (val & mask) >> shift

    return round((val - offset) * scale, 6)
