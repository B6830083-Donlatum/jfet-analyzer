"""Thai equation lines (with substituted values) for the result panel.

ทุกข้อความสร้างจากค่าจริงใน QPointResult/CircuitInput ห้าม hardcode ตัวเลขผลลัพธ์
"""

from dataclasses import dataclass

from . import bias
from .device import FAMILY_EMOSFET, threshold_vgs
from .solver import REGION_CUTOFF, REGION_SATURATION, CircuitInput, QPointResult
from .units import fmt_ma, fmt_ohm, fmt_v


@dataclass(frozen=True)
class EquationLine:
    label: str
    text: str


def _threshold_name(dev) -> str:
    return "VT" if dev.family == FAMILY_EMOSFET else "VP"


def _device_line(dev, vgs_v: float, id_a: float, cutoff: bool) -> EquationLine:
    if cutoff:
        return EquationLine(
            "สมการอุปกรณ์",
            f"ID = 0 (Cutoff) เพราะ VGS = {fmt_v(vgs_v)} ≤ {_threshold_name(dev)} = "
            f"{fmt_v(threshold_vgs(dev))}",
        )
    if dev.family == FAMILY_EMOSFET:
        return EquationLine(
            "สมการอุปกรณ์ (Square-law)",
            f"ID = K(VGS − VT)² = {dev.k_a_v2 * 1e3:.3f} mA/V² × "
            f"({fmt_v(vgs_v)} − {fmt_v(dev.vt_v)})² = {fmt_ma(id_a)}",
        )
    return EquationLine(
        "สมการอุปกรณ์ (Shockley)",
        f"ID = IDSS(1 − VGS/VP)² = {fmt_ma(dev.idss_a)} × "
        f"(1 − ({fmt_v(vgs_v)})/({fmt_v(dev.vp_v)}))² = {fmt_ma(id_a)}",
    )


def _bias_lines(case: CircuitInput, case_def: bias.CircuitCase, result: QPointResult) -> list[EquationLine]:
    method = case_def.method
    idq = result.idq_a or 0.0
    vgsq = result.vgsq_v

    if method == bias.METHOD_FIXED:
        return [EquationLine(
            "ไบอัส Fixed Bias",
            f"VGS = VG − ID·RS = {fmt_v(case.vg_v)} − {fmt_ma(idq)} × "
            f"{fmt_ohm(case.rs_ohm)} = {fmt_v(vgsq)}",
        )]
    if method == bias.METHOD_SELF:
        return [EquationLine(
            "ไบอัส Self-Bias",
            f"VGS = 0 − ID·RS = −{fmt_ma(idq)} × {fmt_ohm(case.rs_ohm)} = {fmt_v(vgsq)}",
        )]
    if method == bias.METHOD_DIVIDER:
        vg = bias.divider_gate_voltage(case.vdd_v, case.r1_ohm, case.r2_ohm)
        return [
            EquationLine(
                "ไบอัส Voltage Divider (VG)",
                f"VG = VDD·R2/(R1+R2) = {fmt_v(case.vdd_v)} × {fmt_ohm(case.r2_ohm)} / "
                f"({fmt_ohm(case.r1_ohm)} + {fmt_ohm(case.r2_ohm)}) = {fmt_v(vg)}",
            ),
            EquationLine(
                "ไบอัส Voltage Divider (VGS)",
                f"VGS = VG − ID·RS = {fmt_v(vg)} − {fmt_ma(idq)} × "
                f"{fmt_ohm(case.rs_ohm)} = {fmt_v(vgsq)}",
            ),
        ]
    # Drain-to-Gate Feedback
    vd = case.vdd_v - idq * case.rd_ohm
    return [
        EquationLine(
            "ไบอัส Drain Feedback (VG)",
            f"VG = VD = VDD − ID·RD = {fmt_v(case.vdd_v)} − {fmt_ma(idq)} × "
            f"{fmt_ohm(case.rd_ohm)} = {fmt_v(vd)}",
        ),
        EquationLine(
            "ไบอัส Drain Feedback (VGS)",
            f"VGS = VG − ID·RS = {fmt_v(vd)} − {fmt_ma(idq)} × "
            f"{fmt_ohm(case.rs_ohm)} = {fmt_v(vgsq)}",
        ),
    ]


def _load_line(case: CircuitInput, result: QPointResult) -> EquationLine:
    idq = result.idq_a or 0.0
    return EquationLine(
        "Drain Load Line",
        f"VDS = VDD − ID(RD + RS) = {fmt_v(case.vdd_v)} − {fmt_ma(idq)} × "
        f"({fmt_ohm(case.rd_ohm)} + {fmt_ohm(case.rs_ohm)}) = {fmt_v(result.vdsq_v)}",
    )


def _region_line(dev, result: QPointResult) -> EquationLine:
    name = _threshold_name(dev)
    if result.region == REGION_CUTOFF:
        return EquationLine(
            "Operating Region",
            f"Cutoff: VGS = {fmt_v(result.vgsq_v)} ≤ {name} → ID = 0",
        )
    vds_min = result.vgsq_v - threshold_vgs(dev)
    if result.region == REGION_SATURATION:
        return EquationLine(
            "Operating Region",
            f"VDS = {fmt_v(result.vdsq_v)} ≥ VGS − {name} = {fmt_v(vds_min)} → Saturation",
        )
    return EquationLine(
        "Operating Region",
        f"VDS = {fmt_v(result.vdsq_v)} < VGS − {name} = {fmt_v(vds_min)} → "
        f"ไม่อยู่ใน Saturation (Ohmic)",
    )


def equation_lines(case: CircuitInput, result: QPointResult) -> tuple[EquationLine, ...]:
    if result.vgsq_v is None:
        return ()
    case_def = bias.get_case(case.case_id)
    idq = result.idq_a or 0.0
    cutoff = result.region == REGION_CUTOFF
    lines = [_device_line(case.device, result.vgsq_v, idq, cutoff)]
    lines.extend(_bias_lines(case, case_def, result))
    lines.append(_load_line(case, result))
    lines.append(_region_line(case.device, result))
    return tuple(lines)
