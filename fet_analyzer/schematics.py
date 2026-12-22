"""Standard-symbol SVG circuit schematics for each FET family and bias method.

Layout แบบ block diagram ตามแบบตำรา: ราง VDD ด้านบน, FET กลาง (ขา G/D/S),
RD/RS ตามวงจร, และ Gate ต่อตาม Bias Method (VGG battery / RG ลงกราวด์ /
R1-R2 divider / RG จาก Drain)  ค่าที่แสดงมาจาก `values` (SI: V และ Ω)
"""

from html import escape

from . import bias
from .device import FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET, FAMILY_LABELS_TH
from .units import fmt_ohm, fmt_v

WIDTH = 560
HEIGHT = 330

MAIN_X = 300          # แกน drain-source
GATE_NODE_X = 250     # จุดต่อขา Gate
FET_Y = 170

INK = "#17344b"


def _wire(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{INK}" stroke-width="2"/>')


def _dot(x, y):
    return f'<circle cx="{x}" cy="{y}" r="3.4" fill="{INK}"/>'


def _label(x, y, text, anchor="middle", size=12.5, weight="400", fill=INK):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" font-family="Tahoma, Arial">{escape(text)}</text>')


def _ground(x, y):
    """Ground symbol; y คือจุดเริ่มต้นของก้านต่อลงดิน."""
    return "\n".join([
        _wire(x, y, x, y + 8),
        f'<line x1="{x - 16}" y1="{y + 8}" x2="{x + 16}" y2="{y + 8}" stroke="{INK}" stroke-width="2"/>',
        f'<line x1="{x - 10}" y1="{y + 13}" x2="{x + 10}" y2="{y + 13}" stroke="{INK}" stroke-width="2"/>',
        f'<line x1="{x - 5}" y1="{y + 18}" x2="{x + 5}" y2="{y + 18}" stroke="{INK}" stroke-width="2"/>',
    ])


def _resistor_v(x, y1, y2, name, value_text=None, peaks=6, amp=7, side="right"):
    """Resistor แบบ zigzag (ANSI) แนวตั้ง + label ชื่อ/ค่าที่ด้านข้าง."""
    points = [(x, y1)]
    step = (y2 - y1) / peaks
    for i in range(peaks):
        y = y1 + step * (i + 0.5)
        points.append((x + (amp if i % 2 == 0 else -amp), y))
    points.append((x, y2))
    pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
    text = name if value_text is None else f"{name} = {value_text}"
    mid = (y1 + y2) / 2
    if side == "right":
        lx, anchor = x + amp + 8, "start"
    else:
        lx, anchor = x - amp - 8, "end"
    return "\n".join([
        f'<polyline class="resistor" points="{pts}" fill="none" stroke="{INK}" stroke-width="2"/>',
        _label(lx, mid + 4, text, anchor),
    ])


def _battery_v(x, y, name, value_text, positive_up=True):
    """Battery symbol แนวตั้ง (แผ่นยาว = ขั้วบวก) ช่วง y ถึง y+34 + label ด้านซ้าย.

    positive_up=False จะกลับขั้ว (แผ่นสั้นอยู่บน) สำหรับ VGG ติดลบ
    """
    long_w, short_w = 32.0, 16.0
    first, second = (long_w, short_w) if positive_up else (short_w, long_w)
    plates = [
        (y + 6, first),
        (y + 13, second),
        (y + 20, first),
        (y + 27, second),
    ]
    parts = ['<g class="battery">', _wire(x, y, x, y + 6)]
    for py, width in plates:
        weight = "2.5" if width == long_w else "3"
        parts.append(f'<line x1="{x - width / 2}" y1="{py}" x2="{x + width / 2}" '
                     f'y2="{py}" stroke="{INK}" stroke-width="{weight}"/>')
    parts += [
        _wire(x, y + 27, x, y + 34),
        "</g>",
        _label(x - 22, y + 20, f"{name} = {value_text}", "end"),
    ]
    return "\n".join(parts)


def _arrow_right(tip_x, tip_y):
    """ลูกศรชี้ขวา (ปลายที่ tip_x) สำหรับ gate ของ N-channel JFET."""
    return (f'<path d="M{tip_x} {tip_y} L{tip_x - 8} {tip_y - 4} '
            f'L{tip_x - 8} {tip_y + 4} Z" fill="{INK}"/>')


def _arrow_left(tip_x, tip_y):
    """ลูกศรชี้ซ้าย (ปลายที่ tip_x) สำหรับ substrate ของ N-channel MOSFET."""
    return (f'<path d="M{tip_x} {tip_y} L{tip_x + 8} {tip_y - 4} '
            f'L{tip_x + 8} {tip_y + 4} Z" fill="{INK}"/>')


def _fet_symbol(family, x, y):
    parts = [
        _wire(x, y - 30, x, y - 14),  # drain lead
        _wire(x, y + 14, x, y + 30),  # source lead
        _label(x - 34, y - 6, "G", size=11.5, weight="700"),
        _label(x + 8, y - 24, "D", anchor="start", size=11.5, weight="700"),
        _label(x + 8, y + 36, "S", anchor="start", size=11.5, weight="700"),
    ]
    if family == FAMILY_JFET:
        parts += [
            f'<line x1="{x}" y1="{y - 14}" x2="{x}" y2="{y + 14}" '
            f'stroke="{INK}" stroke-width="4"/>',
            _wire(x - 26, y, x - 10, y),
            _arrow_right(x, y),
        ]
    else:
        # gate plate แยกจาก channel (มี oxide)
        parts += [
            f'<line x1="{x - 10}" y1="{y - 14}" x2="{x - 10}" y2="{y + 14}" '
            f'stroke="{INK}" stroke-width="3"/>',
            _wire(x - 26, y, x - 10, y),
        ]
        if family == FAMILY_DMOSFET:
            parts.append(f'<line x1="{x}" y1="{y - 14}" x2="{x}" y2="{y + 14}" '
                         f'stroke="{INK}" stroke-width="4"/>')
        else:  # e-MOSFET: channel ขาดเป็นท่อน (enhancement)
            for y1, y2 in ((y - 14, y - 6), (y - 4, y + 4), (y + 6, y + 14)):
                parts.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" '
                             f'stroke="{INK}" stroke-width="4"/>')
        # substrate (body) stub + ลูกศรชี้เข้า channel สำหรับ N-channel
        parts += [_wire(x, y, x + 12, y), _arrow_left(x + 1, y)]
    return parts


def schematic_svg(family: str, method: str, values: dict[str, float]) -> str:
    vdd = values.get("vdd", 0.0)
    rd = values.get("rd", 0.0)
    rs = values.get("rs", 0.0)
    rg = values.get("rg", 0.0)
    r1 = values.get("r1", 0.0)
    r2 = values.get("r2", 0.0)
    vg = values.get("vg", 0.0)
    family_label = FAMILY_LABELS_TH.get(family, family)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" data-device="{family}" data-bias="{method}" role="img">',
        f"<title>Schematic: {escape(family_label)} · {escape(method)}</title>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#f7fafc"/>',
        _wire(90, 40, 470, 40),
        _label(90, 30, f"VDD = {fmt_v(vdd, 1)}", "start"),
    ]

    # RD ระหว่างราง VDD กับ Drain
    if rd > 0:
        parts += [
            _wire(MAIN_X, 40, MAIN_X, 60),
            _resistor_v(MAIN_X, 60, 100, "RD", fmt_ohm(rd)),
            _wire(MAIN_X, 100, MAIN_X, FET_Y - 30),
        ]
    else:
        parts.append(_wire(MAIN_X, 40, MAIN_X, FET_Y - 30))

    parts += _fet_symbol(family, MAIN_X, FET_Y)
    parts.append(_label(MAIN_X, 295, family_label))

    # RS ระหว่าง Source กับกราวด์
    if rs > 0:
        parts += [
            _wire(MAIN_X, FET_Y + 30, MAIN_X, FET_Y + 40),
            _resistor_v(MAIN_X, FET_Y + 40, FET_Y + 80, "RS", fmt_ohm(rs)),
            _wire(MAIN_X, FET_Y + 80, MAIN_X, FET_Y + 95),
            _ground(MAIN_X, FET_Y + 95),
        ]
    else:
        parts += [_wire(MAIN_X, FET_Y + 30, MAIN_X, FET_Y + 95), _ground(MAIN_X, FET_Y + 95)]

    # Gate ต่อตาม Bias Method
    parts.append(_wire(MAIN_X - 26, FET_Y, GATE_NODE_X, FET_Y))
    if method == bias.METHOD_FIXED:
        parts += [
            _wire(GATE_NODE_X, FET_Y, 150, FET_Y),
            _wire(150, FET_Y, 150, FET_Y + 8),
            _battery_v(150, FET_Y + 8, "VGG", fmt_v(vg, 1), positive_up=vg >= 0),
            _wire(150, FET_Y + 42, 150, FET_Y + 55),
            _ground(150, FET_Y + 55),
        ]
    elif method == bias.METHOD_SELF:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y + 10),
            _resistor_v(GATE_NODE_X, FET_Y + 10, FET_Y + 50, "RG",
                        fmt_ohm(rg) if rg > 0 else None, side="left"),
            _wire(GATE_NODE_X, FET_Y + 50, GATE_NODE_X, FET_Y + 65),
            _ground(GATE_NODE_X, FET_Y + 65),
        ]
    elif method == bias.METHOD_DIVIDER:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y - 30),
            _resistor_v(GATE_NODE_X, FET_Y - 70, FET_Y - 30, "R1", fmt_ohm(r1)),
            _wire(GATE_NODE_X, FET_Y - 70, GATE_NODE_X, 40),
            _dot(GATE_NODE_X, 40),
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y + 20),
            _resistor_v(GATE_NODE_X, FET_Y + 20, FET_Y + 60, "R2", fmt_ohm(r2)),
            _wire(GATE_NODE_X, FET_Y + 60, GATE_NODE_X, FET_Y + 75),
            _ground(GATE_NODE_X, FET_Y + 75),
        ]
    elif method == bias.METHOD_FEEDBACK:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y - 20),
            _resistor_v(GATE_NODE_X, FET_Y - 50, FET_Y - 20, "RG",
                        fmt_ohm(rg) if rg > 0 else None, side="left"),
            _wire(GATE_NODE_X, FET_Y - 50, GATE_NODE_X, FET_Y - 60),
            _wire(GATE_NODE_X, FET_Y - 60, MAIN_X, FET_Y - 60),
            _dot(MAIN_X, FET_Y - 60),
        ]
    else:
        raise ValueError(f"ไม่รู้จักวิธีไบอัส: {method!r}")

    parts.append("</svg>")
    return "\n".join(parts)
