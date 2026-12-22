"""Unit conversions between the web UI units and SI units used inside the analyzer.

UI units follow the lab sheet: V, kΩ, mA, and mA/V² for e-MOSFET K.
Internal units are SI: V, Ω, A, A/V².
"""

MA_PER_A = 1e3
OHM_PER_KOHM = 1e3


def ma_to_a(value_ma: float) -> float:
    return value_ma / MA_PER_A


def a_to_ma(value_a: float) -> float:
    return value_a * MA_PER_A


def kohm_to_ohm(value_kohm: float) -> float:
    return value_kohm * OHM_PER_KOHM


def ohm_to_kohm(value_ohm: float) -> float:
    return value_ohm / OHM_PER_KOHM


def k_ma_v2_to_a_v2(value_ma_v2: float) -> float:
    return value_ma_v2 / MA_PER_A


def fmt_v(value_v: float, digits: int = 3) -> str:
    return f"{value_v:.{digits}f} V"


def fmt_ma(value_a: float, digits: int = 3) -> str:
    return f"{value_a * MA_PER_A:.{digits}f} mA"


def fmt_ohm(value_ohm: float) -> str:
    if abs(value_ohm) >= 1e6:
        return f"{value_ohm / 1e6:g} MΩ"
    if abs(value_ohm) >= OHM_PER_KOHM:
        return f"{value_ohm / OHM_PER_KOHM:g} kΩ"
    return f"{value_ohm:g} Ω"


def fmt_mw(value_w: float, digits: int = 3) -> str:
    return f"{value_w * 1e3:.{digits}f} mW"
