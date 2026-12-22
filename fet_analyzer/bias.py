"""Bias-circuit relations and the EE01-EE09 case registry.

ทุกวงจรเขียนเป็น Bias Line รูปเดียว: VGS = A - B*ID
- Fixed          : A = VG (gate supply), B = RS
- Self-Bias      : A = 0,                B = RS
- Voltage Divider: A = VDD*R2/(R1+R2),  B = RS
- Drain Feedback : A = VDD,              B = RD + RS
"""

from dataclasses import dataclass

from .device import FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET

METHOD_FIXED = "fixed"
METHOD_SELF = "self"
METHOD_DIVIDER = "divider"
METHOD_FEEDBACK = "feedback"
METHODS = (METHOD_FIXED, METHOD_SELF, METHOD_DIVIDER, METHOD_FEEDBACK)

METHOD_LABELS_TH = {
    METHOD_FIXED: "Fixed Bias",
    METHOD_SELF: "Self-Bias",
    METHOD_DIVIDER: "Voltage-Divider Bias",
    METHOD_FEEDBACK: "Drain-to-Gate Feedback",
}


@dataclass(frozen=True)
class CircuitCase:
    case_id: str
    family: str
    method: str
    label_th: str
    needs: tuple[str, ...]


CASES: dict[str, CircuitCase] = {
    "EE01": CircuitCase("EE01", FAMILY_JFET, METHOD_FIXED, "JFET · Fixed Bias",
                        ("vdd", "vg", "rd", "idss", "vp")),
    "EE02": CircuitCase("EE02", FAMILY_JFET, METHOD_SELF, "JFET · Self-Bias",
                        ("vdd", "rd", "rs", "rg", "idss", "vp")),
    "EE03": CircuitCase("EE03", FAMILY_JFET, METHOD_DIVIDER, "JFET · Voltage Divider",
                        ("vdd", "rd", "rs", "r1", "r2", "idss", "vp")),
    "EE04": CircuitCase("EE04", FAMILY_DMOSFET, METHOD_FIXED, "d-MOSFET · Fixed Bias",
                        ("vdd", "vg", "rd", "idss", "vp")),
    "EE05": CircuitCase("EE05", FAMILY_DMOSFET, METHOD_SELF, "d-MOSFET · Self-Bias",
                        ("vdd", "rd", "rs", "rg", "idss", "vp")),
    "EE06": CircuitCase("EE06", FAMILY_DMOSFET, METHOD_DIVIDER, "d-MOSFET · Voltage Divider",
                        ("vdd", "rd", "rs", "r1", "r2", "idss", "vp")),
    "EE07": CircuitCase("EE07", FAMILY_EMOSFET, METHOD_FIXED, "e-MOSFET · Fixed Bias",
                        ("vdd", "vg", "rd", "vt", "k")),
    "EE08": CircuitCase("EE08", FAMILY_EMOSFET, METHOD_DIVIDER, "e-MOSFET · Voltage Divider",
                        ("vdd", "rd", "rs", "r1", "r2", "vt", "k")),
    "EE09": CircuitCase("EE09", FAMILY_EMOSFET, METHOD_FEEDBACK, "e-MOSFET · Drain Feedback",
                        ("vdd", "rd", "rg", "vt", "k")),
}

CASE_ORDER = tuple(CASES)


def get_case(case_id: str) -> CircuitCase:
    try:
        return CASES[case_id]
    except KeyError:
        raise KeyError(f"ไม่รู้จักรหัสวงจร: {case_id!r}") from None


def cases_for(family: str) -> list[CircuitCase]:
    return [case for case in CASES.values() if case.family == family]


def divider_gate_voltage(vdd_v: float, r1_ohm: float, r2_ohm: float) -> float:
    if r1_ohm < 0 or r2_ohm < 0 or (r1_ohm + r2_ohm) <= 0:
        raise ValueError("R1 และ R2 ต้องไม่ติดลบ และ R1 + R2 ต้องมากกว่า 0")
    return vdd_v * r2_ohm / (r1_ohm + r2_ohm)


def bias_line(method: str, *, vdd_v: float, vg_v: float = 0.0, rd_ohm: float = 0.0,
              rs_ohm: float = 0.0, r1_ohm: float = 0.0, r2_ohm: float = 0.0) -> tuple[float, float]:
    """Return (A, B) of VGS = A - B*ID (V and ohm)."""
    if method == METHOD_FIXED:
        return vg_v, rs_ohm
    if method == METHOD_SELF:
        return 0.0, rs_ohm
    if method == METHOD_DIVIDER:
        return divider_gate_voltage(vdd_v, r1_ohm, r2_ohm), rs_ohm
    if method == METHOD_FEEDBACK:
        return vdd_v, rd_ohm + rs_ohm
    raise ValueError(f"ไม่รู้จักวิธีไบอัส: {method!r}")


def node_voltages(method: str, *, vdd_v: float, vg_v: float = 0.0, rd_ohm: float = 0.0,
                  rs_ohm: float = 0.0, r1_ohm: float = 0.0, r2_ohm: float = 0.0,
                  id_a: float) -> dict[str, float]:
    """Node voltages VG, VS, VD (V) for the given drain current."""
    vs = id_a * rs_ohm
    vd = vdd_v - id_a * rd_ohm
    if method == METHOD_FIXED:
        vg = vg_v
    elif method == METHOD_SELF:
        vg = 0.0
    elif method == METHOD_DIVIDER:
        vg = divider_gate_voltage(vdd_v, r1_ohm, r2_ohm)
    elif method == METHOD_FEEDBACK:
        vg = vd
    else:
        raise ValueError(f"ไม่รู้จักวิธีไบอัส: {method!r}")
    return {"vg": vg, "vs": vs, "vd": vd}
