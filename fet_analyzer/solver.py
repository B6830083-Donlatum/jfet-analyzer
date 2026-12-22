"""DC Q-point solver for the nine FET bias circuits (EE01-EE09).

หลักการ: ทุกวงจรคือ Bias Line  VGS = A - B*ID  ตัดกับสมการอุปกรณ์
- JFET / d-MOSFET : Shockley ID = IDSS(1 - VGS/VP)^2
- e-MOSFET       : Square-law ID = K(VGS - VT)^2
แล้วกรองรากทางฟิสิกส์ (ID >= 0 และ VGS อยู่ในช่วงแบบจำลอง)
ก่อนรายงาน Q-point และตรวจ Saturation (VDS >= VGS - VP/VT)

Units are SI: A, V, ohm.
"""

from dataclasses import dataclass

from . import bias
from .device import (
    FAMILY_EMOSFET,
    DeviceParams,
    is_cutoff,
    min_vds_saturation,
    transfer_current,
    validate_device,
    vgs_in_model_range,
)

STATUS_VALID = "valid"
STATUS_CUTOFF = "cutoff"
STATUS_WARNING = "warning"
STATUS_ERROR = "error"

REGION_SATURATION = "saturation"
REGION_OHMIC = "ohmic"
REGION_CUTOFF = "cutoff"

TOL_A = 1e-12
TOL_V = 1e-9


@dataclass(frozen=True)
class CircuitInput:
    case_id: str
    vdd_v: float
    device: DeviceParams
    vg_v: float = 0.0
    rd_ohm: float = 0.0
    rs_ohm: float = 0.0
    rg_ohm: float = 0.0
    r1_ohm: float = 0.0
    r2_ohm: float = 0.0


@dataclass(frozen=True)
class QPointResult:
    status: str
    region: str | None
    message_th: str
    idq_a: float | None
    vgsq_v: float | None
    vdsq_v: float | None
    vg_v: float | None
    vs_v: float | None
    vd_v: float | None
    roots_a: tuple[float, ...]
    bias_a_v: float
    bias_b_ohm: float
    vds_min_v: float | None = None
    pd_w: float | None = None


def validate_circuit(case: CircuitInput) -> list[str]:
    try:
        case_def = bias.get_case(case.case_id)
    except KeyError:
        return [f"ไม่รู้จักรหัสวงจร: {case.case_id}"]
    errors: list[str] = []
    if case_def.family != case.device.family:
        errors.append("ชนิด FET ไม่ตรงกับวงจรที่เลือก")
    if case.vdd_v <= 0:
        errors.append("VDD ต้องมากกว่า 0 V")
    if case.rd_ohm < 0:
        errors.append("RD ต้องไม่ติดลบ")
    if case.rs_ohm < 0:
        errors.append("RS ต้องไม่ติดลบ")
    if case.rg_ohm < 0:
        errors.append("RG ต้องไม่ติดลบ")
    if case_def.method == bias.METHOD_DIVIDER:
        if case.r1_ohm <= 0 or case.r2_ohm <= 0:
            errors.append("R1 และ R2 ต้องมากกว่า 0")
    errors.extend(validate_device(case.device))
    return errors


def _error_result(message: str, a_v: float = 0.0, b_ohm: float = 0.0) -> QPointResult:
    return QPointResult(
        status=STATUS_ERROR,
        region=None,
        message_th=message,
        idq_a=None,
        vgsq_v=None,
        vdsq_v=None,
        vg_v=None,
        vs_v=None,
        vd_v=None,
        roots_a=(),
        bias_a_v=a_v,
        bias_b_ohm=b_ohm,
    )


def _quadratic_roots(qa: float, qb: float, qc: float) -> list[float]:
    if qa == 0.0:
        return []
    disc = qb * qb - 4.0 * qa * qc
    if disc < 0.0:
        return []
    sq = disc ** 0.5
    return [(-qb + sq) / (2.0 * qa), (-qb - sq) / (2.0 * qa)]


def _device_quadratic(dev: DeviceParams, a_v: float, b_ohm: float) -> tuple[float, float, float]:
    """(qa, qb, qc) of qa*ID^2 + qb*ID + qc = 0 after substituting VGS = A - B*ID."""
    if dev.family == FAMILY_EMOSFET:
        u = a_v - dev.vt_v
        return dev.k_a_v2 * b_ohm * b_ohm, -(2.0 * dev.k_a_v2 * u * b_ohm + 1.0), dev.k_a_v2 * u * u
    # Shockley for JFET and d-MOSFET
    u = 1.0 - a_v / dev.vp_v
    w = b_ohm / dev.vp_v
    return dev.idss_a * w * w, 2.0 * dev.idss_a * u * w - 1.0, dev.idss_a * u * u


def solve_q_point(case: CircuitInput) -> QPointResult:
    errors = validate_circuit(case)
    if errors:
        return _error_result("; ".join(errors))

    case_def = bias.get_case(case.case_id)
    method = case_def.method
    dev = case.device
    a_v, b_ohm = bias.bias_line(
        method, vdd_v=case.vdd_v, vg_v=case.vg_v, rd_ohm=case.rd_ohm,
        rs_ohm=case.rs_ohm, r1_ohm=case.r1_ohm, r2_ohm=case.r2_ohm,
    )
    nodes_kwargs = dict(vdd_v=case.vdd_v, vg_v=case.vg_v, rd_ohm=case.rd_ohm,
                        rs_ohm=case.rs_ohm, r1_ohm=case.r1_ohm, r2_ohm=case.r2_ohm)

    # 1) Cutoff: ที่ ID = 0 ได้ VGS = A ซึ่งไม่ถึงเกณฑ์นำกระแส
    if is_cutoff(dev, a_v):
        nodes = bias.node_voltages(method, id_a=0.0, **nodes_kwargs)
        vds = nodes["vd"] - nodes["vs"]
        return QPointResult(
            status=STATUS_CUTOFF,
            region=REGION_CUTOFF,
            message_th=(f"Cutoff: VGS = {a_v:.3f} V ไม่ถึงเกณฑ์นำกระแส "
                        f"จึงได้ ID = 0 และ VDS = {vds:.3f} V"),
            idq_a=0.0,
            vgsq_v=a_v,
            vdsq_v=vds,
            vg_v=nodes["vg"],
            vs_v=nodes["vs"],
            vd_v=nodes["vd"],
            roots_a=(0.0,),
            bias_a_v=a_v,
            bias_b_ohm=b_ohm,
            vds_min_v=None,
            pd_w=0.0,
        )

    # 2) หารากของสมการอุปกรณ์ตัดกับ Bias Line
    if b_ohm == 0.0:  # Fixed Bias ที่ Source กราวด์: Bias Line เป็นเส้นตั้ง
        if not vgs_in_model_range(dev, a_v):
            return _error_result(
                f"VGS = {a_v:.3f} V อยู่นอกขอบเขตแบบจำลองของ FET ชนิดนี้", a_v, b_ohm)
        raw_roots = [transfer_current(dev, a_v)]
    else:
        raw_roots = _quadratic_roots(*_device_quadratic(dev, a_v, b_ohm))

    # 3) กรองรากทางฟิสิกส์
    valid_roots: list[float] = []
    for root in raw_roots:
        if root < -TOL_A:
            continue
        root = max(root, 0.0)
        if vgs_in_model_range(dev, a_v - b_ohm * root):
            valid_roots.append(root)

    if not valid_roots:
        if not raw_roots:
            message = "ไม่มีจุดตัดจริงระหว่างสมการอุปกรณ์กับสมการไบอัส (discriminant < 0)"
        else:
            message = ("จุดตัดของสมการอยู่นอกขอบเขตแบบจำลอง "
                       "(VGS ไม่ผ่านช่วงแรงดันที่อุปกรณ์รองรับ)")
        return _error_result(message, a_v, b_ohm)

    # 4) Q-point
    idq = min(valid_roots)
    vgsq = a_v - b_ohm * idq
    nodes = bias.node_voltages(method, id_a=idq, **nodes_kwargs)
    vdsq = nodes["vd"] - nodes["vs"]
    vds_min = min_vds_saturation(dev, vgsq)
    threshold_name = "VT" if dev.family == FAMILY_EMOSFET else "VP"

    # 5) Operating region
    if vdsq < 0.0:
        status, region = STATUS_WARNING, REGION_OHMIC
        message = (f"คำเตือน: VDS = {vdsq:.3f} V ติดลบ วงจรไม่มีจุดทำงานที่ใช้ได้ "
                   f"ในแบบจำลองอุดมคติ")
    elif vdsq < vds_min - TOL_V:
        status, region = STATUS_WARNING, REGION_OHMIC
        message = (f"คำเตือน: VDS = {vdsq:.3f} V < VGS − {threshold_name} = {vds_min:.3f} V "
                   f"ไม่อยู่ใน Saturation (Ohmic) แบบจำลองไม่ยืนยัน Q-point นี้")
    else:
        status, region = STATUS_VALID, REGION_SATURATION
        message = (f"จุดทำงานอยู่ใน Saturation: VDS = {vdsq:.3f} V "
                   f"≥ VGS − {threshold_name} = {vds_min:.3f} V")

    if len(valid_roots) > 1:
        message += " (พบจุดตัดมากกว่าหนึ่งจุด เลือกจุดที่ ID ต่ำกว่า)"

    return QPointResult(
        status=status,
        region=region,
        message_th=message,
        idq_a=idq,
        vgsq_v=vgsq,
        vdsq_v=vdsq,
        vg_v=nodes["vg"],
        vs_v=nodes["vs"],
        vd_v=nodes["vd"],
        roots_a=tuple(valid_roots),
        bias_a_v=a_v,
        bias_b_ohm=b_ohm,
        vds_min_v=vds_min,
        pd_w=vdsq * idq,
    )
