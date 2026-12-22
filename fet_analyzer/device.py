"""FET device models for N-channel DC analysis (JFET, d-MOSFET, e-MOSFET).

JFET / d-MOSFET : Shockley  ID = IDSS(1 - VGS/VP)^2 , VP = VGS(off) < 0
e-MOSFET        : Square-law ID = K(VGS - VT)^2 , VT > 0, K > 0

Units are SI: A, V, A/V^2.
"""

from dataclasses import dataclass

FAMILY_JFET = "jfet"
FAMILY_DMOSFET = "dmosfet"
FAMILY_EMOSFET = "emosfet"
FAMILIES = (FAMILY_JFET, FAMILY_DMOSFET, FAMILY_EMOSFET)

FAMILY_LABELS_TH = {
    FAMILY_JFET: "JFET",
    FAMILY_DMOSFET: "d-MOSFET (Depletion)",
    FAMILY_EMOSFET: "e-MOSFET (Enhancement)",
}


@dataclass(frozen=True)
class DeviceParams:
    family: str
    idss_a: float = 0.0
    vp_v: float = 0.0
    vt_v: float = 0.0
    k_a_v2: float = 0.0


def validate_device(dev: DeviceParams) -> list[str]:
    """Return Thai error messages; empty list means the parameters are usable."""
    if dev.family not in FAMILIES:
        return [f"ชนิด FET ไม่ถูกต้อง: {dev.family!r}"]
    errors: list[str] = []
    if dev.family in (FAMILY_JFET, FAMILY_DMOSFET):
        if dev.idss_a <= 0:
            errors.append("IDSS ต้องมากกว่า 0")
        if dev.vp_v >= 0:
            errors.append("VP (VGS(off)) ต้องเป็นค่าติดลบ สำหรับ N-channel")
    else:
        if dev.vt_v <= 0:
            errors.append("VT ต้องมากกว่า 0")
        if dev.k_a_v2 <= 0:
            errors.append("K ต้องมากกว่า 0")
    return errors


def _require_valid(dev: DeviceParams) -> None:
    errors = validate_device(dev)
    if errors:
        raise ValueError("; ".join(errors))


def threshold_vgs(dev: DeviceParams) -> float:
    """VGS where conduction starts: VP for JFET/d-MOSFET, VT for e-MOSFET."""
    _require_valid(dev)
    if dev.family in (FAMILY_JFET, FAMILY_DMOSFET):
        return dev.vp_v
    return dev.vt_v


def is_cutoff(dev: DeviceParams, vgs_v: float) -> bool:
    return vgs_v <= threshold_vgs(dev)


def vgs_in_model_range(dev: DeviceParams, vgs_v: float) -> bool:
    _require_valid(dev)
    if dev.family == FAMILY_JFET:
        return dev.vp_v <= vgs_v <= 0.0
    if dev.family == FAMILY_DMOSFET:
        return vgs_v >= dev.vp_v
    return vgs_v > dev.vt_v


def transfer_current(dev: DeviceParams, vgs_v: float) -> float:
    """Drain current ID (A) for a given VGS (V). Cutoff returns 0.0."""
    _require_valid(dev)
    if is_cutoff(dev, vgs_v):
        return 0.0
    if dev.family == FAMILY_EMOSFET:
        return dev.k_a_v2 * (vgs_v - dev.vt_v) ** 2
    if dev.family == FAMILY_JFET and vgs_v > 0.0:
        raise ValueError("VGS > 0 อยู่นอกขอบเขตแบบจำลองของ N-channel JFET")
    return dev.idss_a * (1.0 - vgs_v / dev.vp_v) ** 2


def min_vds_saturation(dev: DeviceParams, vgs_v: float) -> float:
    """Minimum VDS to stay in saturation: VGS - VP or VGS - VT."""
    return vgs_v - threshold_vgs(dev)
