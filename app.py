"""Flask entry point for the FET Bias & Q-Point Analyzer (ENG29 2121 · Lab 06).

หน้าเดียว GET / : รับ query string (หน่วย UI: V, kΩ, mA, mA/V²)
แปลงเป็น SI ที่นี่จุดเดียว แล้วเรียก solver/report
"""

import math

from flask import Flask, render_template, request

from fet_analyzer import bias, charts, report, schematics
from fet_analyzer.device import FAMILY_EMOSFET, DeviceParams
from fet_analyzer.solver import (
    REGION_CUTOFF,
    REGION_OHMIC,
    REGION_SATURATION,
    STATUS_ERROR,
    CircuitInput,
    solve_q_point,
)
from fet_analyzer.units import (
    fmt_ma,
    fmt_mw,
    fmt_v,
    k_ma_v2_to_a_v2,
    kohm_to_ohm,
    ma_to_a,
)

app = Flask(__name__)

DEFAULT_CASE_ID = "EE02"

# ค่าตัวอย่างหน่วย UI (V, kΩ, mA, mA/V²) ตามใบงาน/ค่าที่เลือกไว้สำหรับ EE01, EE05
CASE_DEFAULTS: dict[str, dict[str, float]] = {
    "EE01": {"vdd": 15.0, "vg": -1.0, "rd": 2.0, "idss": 8.0, "vp": -4.0},
    "EE02": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "rg": 1000.0, "idss": 8.0, "vp": -4.0},
    "EE03": {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "r1": 400.0, "r2": 100.0, "idss": 8.0, "vp": -4.0},
    "EE04": {"vdd": 15.0, "vg": 1.0, "rd": 0.5, "idss": 8.0, "vp": -4.0},
    "EE05": {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "rg": 1000.0, "idss": 8.0, "vp": -4.0},
    "EE06": {"vdd": 15.0, "rd": 0.5, "rs": 0.2, "r1": 400.0, "r2": 100.0, "idss": 8.0, "vp": -4.0},
    "EE07": {"vdd": 15.0, "vg": 4.0, "rd": 2.0, "vt": 2.0, "k": 1.0},
    "EE08": {"vdd": 15.0, "rd": 2.0, "rs": 0.5, "r1": 200.0, "r2": 100.0, "vt": 2.0, "k": 0.5},
    "EE09": {"vdd": 12.0, "rd": 2.0, "rg": 1000.0, "vt": 2.0, "k": 1.0},
}

FIELD_LABELS = {
    "vdd": "VDD",
    "vg": "VG / VGG",
    "rd": "RD",
    "rs": "RS",
    "rg": "RG",
    "r1": "R1",
    "r2": "R2",
    "idss": "IDSS",
    "vp": "VP",
    "vt": "VT",
    "k": "K",
}

FIELD_UNITS = {
    "vdd": "V",
    "vg": "V",
    "rd": "kΩ",
    "rs": "kΩ",
    "rg": "kΩ",
    "r1": "kΩ",
    "r2": "kΩ",
    "idss": "mA",
    "vp": "V",
    "vt": "V",
    "k": "mA/V²",
}

STATUS_LABELS_TH = {
    "valid": "ใช้งานได้ (Saturation)",
    "cutoff": "Cutoff",
    "warning": "คำเตือน",
    "error": "ผิดพลาด",
}

REGION_LABELS_TH = {
    REGION_SATURATION: "อิ่มตัว (Saturation)",
    REGION_OHMIC: "โอห์มมิก (Ohmic)",
    REGION_CUTOFF: "Cutoff",
}


class FormError(Exception):
    """Input จากฟอร์มผิดรูปแบบ (ข้อความเป็นภาษาไทย)."""


def current_case_id(args) -> str:
    case_id = (args.get("case") or DEFAULT_CASE_ID).upper()
    return case_id if case_id in bias.CASES else DEFAULT_CASE_ID


def read_values(args, case_id: str) -> tuple[dict[str, float], dict[str, str]]:
    """คืน (values หน่วย UI, raw strings สำหรับ echo กลับฟอร์ม)."""
    values = dict(CASE_DEFAULTS[case_id])
    raw = {key: str(value) for key, value in values.items()}
    for key in values:
        if key in args:
            text = args.get(key, "")
            raw[key] = text
            if text.strip() == "":
                raise FormError(f"{FIELD_LABELS[key]} ต้องไม่เป็นค่าว่าง ({FIELD_UNITS[key]})")
            try:
                value = float(text)
            except ValueError:
                raise FormError(
                    f"{FIELD_LABELS[key]} ต้องเป็นตัวเลข ({FIELD_UNITS[key]})") from None
            if not math.isfinite(value):
                raise FormError(
                    f"{FIELD_LABELS[key]} ต้องเป็นตัวเลขจำนวนจริงจำกัด ({FIELD_UNITS[key]})")
            values[key] = value
    return values, raw


def build_circuit(case_id: str, values: dict[str, float]) -> CircuitInput:
    family = bias.get_case(case_id).family
    device = DeviceParams(
        family=family,
        idss_a=ma_to_a(values.get("idss", 0.0)),
        vp_v=values.get("vp", 0.0),
        vt_v=values.get("vt", 0.0),
        k_a_v2=k_ma_v2_to_a_v2(values.get("k", 0.0)),
    )
    return CircuitInput(
        case_id=case_id,
        vdd_v=values.get("vdd", 0.0),
        device=device,
        vg_v=values.get("vg", 0.0),
        rd_ohm=kohm_to_ohm(values.get("rd", 0.0)),
        rs_ohm=kohm_to_ohm(values.get("rs", 0.0)),
        rg_ohm=kohm_to_ohm(values.get("rg", 0.0)),
        r1_ohm=kohm_to_ohm(values.get("r1", 0.0)),
        r2_ohm=kohm_to_ohm(values.get("r2", 0.0)),
    )


def display_values(result) -> dict[str, str]:
    if result is None or result.vgsq_v is None:
        return {}
    return {
        "idq": fmt_ma(result.idq_a),
        "vgsq": fmt_v(result.vgsq_v),
        "vdsq": fmt_v(result.vdsq_v),
        "vg": fmt_v(result.vg_v),
        "vs": fmt_v(result.vs_v),
        "vd": fmt_v(result.vd_v),
        "vds_min": fmt_v(result.vds_min_v) if result.vds_min_v is not None else "—",
        "pd": fmt_mw(result.pd_w) if result.pd_w is not None else "—",
    }


def device_line(circuit: CircuitInput) -> str:
    dev = circuit.device
    if dev.family == FAMILY_EMOSFET:
        return f"VT = {fmt_v(dev.vt_v)} · K = {dev.k_a_v2 * 1e3:.3f} mA/V²"
    return f"VP = {fmt_v(dev.vp_v)} · IDSS = {fmt_ma(dev.idss_a)}"


@app.get("/")
def index():
    case_id = current_case_id(request.args)
    case_def = bias.get_case(case_id)

    errors: list[str] = []
    try:
        values, raw = read_values(request.args, case_id)
    except FormError as exc:
        errors.append(str(exc))
        values = dict(CASE_DEFAULTS[case_id])
        raw = {key: request.args.get(key, str(value)) for key, value in values.items()}

    result = None
    equations = ()
    transfer_svg = load_svg = schematic_svg = None
    device_text = ""
    if not errors:
        circuit = build_circuit(case_id, values)
        device_text = device_line(circuit)
        result = solve_q_point(circuit)
        equations = report.equation_lines(circuit, result)
        if result.status != STATUS_ERROR:
            transfer = charts.transfer_chart(
                circuit.device, result.bias_a_v, result.bias_b_ohm, result)
            load = charts.load_line_chart(
                circuit.vdd_v, circuit.rd_ohm, circuit.rs_ohm, result)
            transfer_svg = charts.render_chart_svg(transfer)
            load_svg = charts.render_chart_svg(load)
            schematic_svg = schematics.schematic_svg(
                circuit.device.family,
                case_def.method,
                {
                    "vdd": circuit.vdd_v,
                    "rd": circuit.rd_ohm,
                    "rs": circuit.rs_ohm,
                    "rg": circuit.rg_ohm,
                    "r1": circuit.r1_ohm,
                    "r2": circuit.r2_ohm,
                    "vg": circuit.vg_v,
                },
            )

    return render_template(
        "index.html",
        cases=bias.CASES,
        case_id=case_id,
        case_def=case_def,
        values=values,
        raw=raw,
        errors=errors,
        result=result,
        display=display_values(result),
        device_text=device_text,
        equations=equations,
        transfer_svg=transfer_svg,
        load_svg=load_svg,
        schematic_svg=schematic_svg,
        field_labels=FIELD_LABELS,
        field_units=FIELD_UNITS,
        status_labels=STATUS_LABELS_TH,
        region_labels=REGION_LABELS_TH,
    )


if __name__ == "__main__":
    app.run(debug=True)
