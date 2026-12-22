"""Chart data and SVG rendering for the transfer and drain load-line graphs.

หน่วยที่แสดงบนกราฟ: แกน VGS/VDS เป็น V และแกน ID เป็น mA (หน่วยตามใบงาน)
"""

from dataclasses import dataclass
from html import escape

from .device import FAMILY_EMOSFET, FAMILY_JFET, DeviceParams, transfer_current, vgs_in_model_range
from .solver import QPointResult
from .units import a_to_ma

CURVE_COLOR = "#087d87"
BIAS_COLOR = "#bd7332"
LOAD_COLOR = "#4a6c9f"
Q_COLOR = "#103658"


@dataclass(frozen=True)
class ChartLine:
    label: str
    color: str
    points: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Chart:
    title: str
    x_label: str
    y_label: str
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    lines: tuple[ChartLine, ...]
    q_point: tuple[float, float] | None
    q_label: str
    annotations: tuple[tuple[float, float, str], ...] = ()
    equations: tuple[str, ...] = ()


def _transfer_x_range(dev: DeviceParams, a_v: float, vgsq: float | None) -> tuple[float, float]:
    if dev.family == FAMILY_EMOSFET:
        x_max = max(dev.vt_v, a_v, vgsq or 0.0) * 1.25
        return 0.0, max(x_max, dev.vt_v + 0.5)
    x_min = min(dev.vp_v, a_v, vgsq if vgsq is not None else 0.0) * 1.1
    x_max = max(0.0, a_v, vgsq or 0.0)
    if x_max == 0.0:
        x_max = 0.5
    return x_min, x_max * 1.1


def _curve_domain(dev: DeviceParams, x_range: tuple[float, float]) -> tuple[float, float] | None:
    x0, x1 = x_range
    if dev.family == FAMILY_EMOSFET:
        x0 = max(x0, dev.vt_v + 1e-9)
    else:
        x0 = max(x0, dev.vp_v)
        if dev.family == FAMILY_JFET:
            x1 = min(x1, 0.0)
    if x1 <= x0:
        return None
    return x0, x1


def _transfer_curve(dev: DeviceParams, x_range: tuple[float, float],
                    samples: int) -> tuple[tuple[float, float], ...]:
    domain = _curve_domain(dev, x_range)
    if domain is None:
        return ()
    x0, x1 = domain
    points = []
    for i in range(samples):
        vgs = x0 + (x1 - x0) * i / (samples - 1)
        points.append((vgs, a_to_ma(transfer_current(dev, vgs))))
    return tuple(points)


def _bias_segment(a_v: float, b_ohm: float, x_range: tuple[float, float],
                  y_max_ma: float) -> tuple[tuple[float, float], ...]:
    """ส่วนของ Bias Line ที่อยู่ในกรอบกราฟ (เริ่มจากฝั่ง ID = 0 เสมอ)."""
    x0, x1 = x_range
    if b_ohm == 0.0:  # เส้นตั้ง (Fixed Bias ที่ Source กราวด์)
        if x0 <= a_v <= x1:
            return ((a_v, 0.0), (a_v, y_max_ma))
        return ()
    candidates = [x0, x1, a_v, a_v - b_ohm * (y_max_ma / 1e3)]
    points = []
    for x in candidates:
        if x < x0 - 1e-12 or x > x1 + 1e-12:
            continue
        y = (a_v - x) / b_ohm * 1e3
        if -1e-9 <= y <= y_max_ma + 1e-9:
            points.append((x, max(0.0, min(y_max_ma, y))))
    if len(points) < 2:
        return ()
    points.sort(key=lambda point: point[1])
    return (points[0], points[-1])


def transfer_chart(dev: DeviceParams, a_v: float, b_ohm: float,
                   result: QPointResult, samples: int = 61) -> Chart:
    vgsq = result.vgsq_v
    idq_ma = a_to_ma(result.idq_a) if result.idq_a is not None else None
    x_range = _transfer_x_range(dev, a_v, vgsq)

    curve = _transfer_curve(dev, x_range, samples)
    y_max = max([point[1] for point in curve] + [idq_ma or 0.0]) * 1.15
    if y_max <= 0.0:
        y_max = 1.0
    y_range = (0.0, y_max)

    bias_points = _bias_segment(a_v, b_ohm, x_range, y_max)

    lines = [
        ChartLine("Transfer Characteristic", CURVE_COLOR, curve),
        ChartLine("Bias Line: VGS = A − B·ID", BIAS_COLOR, bias_points),
    ]
    if vgsq is not None and idq_ma is not None:
        q_point = (vgsq, idq_ma)
        q_label = f"Q ({vgsq:.2f} V, {idq_ma:.2f} mA)"
    else:
        q_point, q_label = None, ""

    if dev.family == FAMILY_EMOSFET:
        annotations = ((dev.vt_v, 0.0, "VT"),)
        equations = ("ID = K(VGS − VT)²",)
    else:
        annotations = ((dev.vp_v, 0.0, "VP"), (0.0, a_to_ma(dev.idss_a), "IDSS"))
        equations = ("ID = IDSS(1 − VGS/VP)²",)

    return Chart(
        title="Transfer Characteristic × Bias Line",
        x_label="VGS (V)",
        y_label="ID (mA)",
        x_range=x_range,
        y_range=y_range,
        lines=tuple(lines),
        q_point=q_point,
        q_label=q_label,
        annotations=annotations,
        equations=equations,
    )


def load_line_chart(vdd_v: float, rd_ohm: float, rs_ohm: float,
                    result: QPointResult) -> Chart:
    r_total = rd_ohm + rs_ohm
    id_max_ma = a_to_ma(vdd_v / r_total) if r_total > 0 else 0.0
    idq_ma = a_to_ma(result.idq_a) if result.idq_a is not None else 0.0
    y_max = max(id_max_ma, idq_ma) * 1.15
    if y_max <= 0.0:
        y_max = 1.0

    line = ChartLine("DC Drain Load Line", LOAD_COLOR, ((vdd_v, 0.0), (0.0, id_max_ma)))
    if result.vdsq_v is not None and result.idq_a is not None:
        q_point = (result.vdsq_v, idq_ma)
        q_label = f"Q ({result.vdsq_v:.2f} V, {idq_ma:.2f} mA)"
    else:
        q_point, q_label = None, ""
    return Chart(
        title="DC Drain Load Line × Q-point",
        x_label="VDS (V)",
        y_label="ID (mA)",
        x_range=(0.0, vdd_v if vdd_v > 0 else 1.0),
        y_range=(0.0, y_max),
        lines=(line,),
        q_point=q_point,
        q_label=q_label,
        annotations=((vdd_v, 0.0, "VDD"), (0.0, id_max_ma, "ID(max)")),
        equations=("VDS = VDD − ID(RD + RS)",),
    )


# --- SVG rendering -------------------------------------------------------

LEFT = 70
RIGHT = 20
TOP = 44
BOTTOM = 84
TICKS = 5


def _scale(value: float, vmin: float, vmax: float, pmin: float, pmax: float) -> float:
    if vmax == vmin:
        return (pmin + pmax) / 2.0
    return pmin + (value - vmin) / (vmax - vmin) * (pmax - pmin)


def _fmt_tick(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def render_chart_svg(chart: Chart, *, width: int = 560, height: int = 380) -> str:
    plot_w = width - LEFT - RIGHT
    plot_h = height - TOP - BOTTOM
    x0, x1 = chart.x_range
    y0, y1 = chart.y_range

    def px(x: float) -> float:
        return _scale(x, x0, x1, LEFT, LEFT + plot_w)

    def py(y: float) -> float:
        return _scale(y, y0, y1, TOP + plot_h, TOP)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">',
        f"<title>{escape(chart.title)}</title>",
    ]

    for i in range(TICKS):
        gx = x0 + (x1 - x0) * i / (TICKS - 1)
        gy = y0 + (y1 - y0) * i / (TICKS - 1)
        parts.append(f'<line x1="{px(gx):.1f}" y1="{TOP}" x2="{px(gx):.1f}" '
                     f'y2="{TOP + plot_h}" stroke="#e1ebf0"/>')
        parts.append(f'<text x="{px(gx):.1f}" y="{TOP + plot_h + 18}" text-anchor="middle" '
                     f'font-size="12" fill="#486275">{_fmt_tick(gx)}</text>')
        parts.append(f'<line x1="{LEFT}" y1="{py(gy):.1f}" x2="{LEFT + plot_w}" '
                     f'y2="{py(gy):.1f}" stroke="#e1ebf0"/>')
        parts.append(f'<text x="{LEFT - 8}" y="{py(gy) + 4:.1f}" text-anchor="end" '
                     f'font-size="12" fill="#486275">{_fmt_tick(gy)}</text>')

    # minor grid 4 เส้นต่อช่วง major
    for i in range(TICKS - 1):
        for j in range(1, 5):
            gx = x0 + (x1 - x0) * (i + j / 5) / (TICKS - 1)
            gy = y0 + (y1 - y0) * (i + j / 5) / (TICKS - 1)
            parts.append(f'<line x1="{px(gx):.1f}" y1="{TOP}" x2="{px(gx):.1f}" '
                         f'y2="{TOP + plot_h}" stroke="#f0f5f8"/>')
            parts.append(f'<line x1="{LEFT}" y1="{py(gy):.1f}" x2="{LEFT + plot_w}" '
                         f'y2="{py(gy):.1f}" stroke="#f0f5f8"/>')

    parts.append(f'<path d="M{LEFT} {TOP}V{TOP + plot_h}H{LEFT + plot_w}" fill="none" '
                 f'stroke="#91a8b5" stroke-width="2"/>')
    parts.append(f'<text x="{LEFT + plot_w / 2}" y="{TOP + plot_h + 40}" text-anchor="middle" '
                 f'font-size="13" fill="#17344b">{escape(chart.x_label)}</text>')
    parts.append(f'<text transform="translate(18 {TOP + plot_h / 2}) rotate(-90)" '
                 f'text-anchor="middle" font-size="13" fill="#17344b">{escape(chart.y_label)}</text>')
    parts.append(f'<text x="{LEFT}" y="24" font-size="15" font-weight="700" '
                 f'fill="#103658">{escape(chart.title)}</text>')
    for i, equation in enumerate(chart.equations):
        parts.append(f'<text x="{LEFT}" y="{39 + i * 15}" font-size="11.5" '
                     f'font-style="italic" fill="#486275">{escape(equation)}</text>')

    for line in chart.lines:
        if not line.points:
            continue
        points = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in line.points)
        parts.append(f'<polyline points="{points}" fill="none" stroke="{line.color}" '
                     f'stroke-width="2.6"/>')

    # annotation จุดตัดแกน (เช่น VP, IDSS, VDD)
    for ax, ay, text in chart.annotations:
        tx, ty = px(ax), py(ay)
        if tx < LEFT - 0.5 or tx > LEFT + plot_w + 0.5:
            continue
        if ay <= y0 + 1e-9:  # บนแกน x
            anchor = "middle"
            if ax >= x1 - 1e-9:
                anchor = "end"
            elif ax <= x0 + 1e-9:
                anchor = "start"
            parts.append(f'<text x="{tx:.1f}" y="{ty - 7:.1f}" text-anchor="{anchor}" '
                         f'font-size="11.5" font-weight="700" fill="#486275">{escape(text)}</text>')
        else:  # บนแกน y
            parts.append(f'<text x="{tx + 6:.1f}" y="{ty + 4:.1f}" text-anchor="start" '
                         f'font-size="11.5" font-weight="700" fill="#486275">{escape(text)}</text>')

    if chart.q_point is not None:
        qx, qy = px(chart.q_point[0]), py(chart.q_point[1])
        parts.append(f'<line x1="{qx:.1f}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{TOP + plot_h}" '
                     f'stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<line x1="{LEFT}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{qy:.1f}" '
                     f'stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="6" fill="{Q_COLOR}" '
                     f'stroke="#fff" stroke-width="2.5"/>')
        parts.append(f'<text x="{qx + 10:.1f}" y="{qy - 10:.1f}" font-size="12.5" '
                     f'font-weight="700" fill="{Q_COLOR}">{escape(chart.q_label)}</text>')

    legend_x = LEFT
    for line in chart.lines:
        parts.append(f'<line x1="{legend_x}" y1="{TOP + plot_h + 64}" x2="{legend_x + 18}" '
                     f'y2="{TOP + plot_h + 64}" stroke="{line.color}" stroke-width="3"/>')
        parts.append(f'<text x="{legend_x + 24}" y="{TOP + plot_h + 68}" font-size="11.5" '
                     f'fill="#486275">{escape(line.label)}</text>')
        legend_x += 24 + 7 * len(line.label) + 34

    parts.append("</svg>")
    return "\n".join(parts)
