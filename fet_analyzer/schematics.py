"""Simple SVG circuit schematics for each FET family and bias method.

Block-style diagram: ราง VDD ด้านบน, FET กลาง, RD/RS ตามวงจร,
และ Gate ต่อตาม Bias Method (VGG / RG ลงกราวด์ / R1-R2 / RG จาก Drain)
ค่าที่แสดงมาจาก `values` (SI: V และ Ω)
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


def _wire(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#17344b" stroke-width="2"/>')


def _dot(x, y):
    return f'<circle cx="{x}" cy="{y}" r="3.4" fill="#17344b"/>'


def _label(x, y, text, anchor="middle", size=12.5, weight="400"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="#17344b" font-family="Tahoma, Arial">{escape(text)}</text>')


def _resistor_v(x, y1, y2, width=16):
    return (f'<rect x="{x - width / 2}" y="{y1}" width="{width}" height="{y2 - y1}" '
            f'fill="#fff" stroke="#17344b" stroke-width="2"/>')


def _ground(x, y):
    """Ground symbol; y คือจุดเริ่มต้นของก้านต่อลงดิน."""
    return "\n".join([
        _wire(x, y, x, y + 8),
        f'<line x1="{x - 16}" y1="{y + 8}" x2="{x + 16}" y2="{y + 8}" stroke="#17344b" stroke-width="2"/>',
        f'<line x1="{x - 10}" y1="{y + 13}" x2="{x + 10}" y2="{y + 13}" stroke="#17344b" stroke-width="2"/>',
        f'<line x1="{x - 5}" y1="{y + 18}" x2="{x + 5}" y2="{y + 18}" stroke="#17344b" stroke-width="2"/>',
    ])


def _fet_symbol(family, x, y):
    parts = [
        _wire(x, y - 30, x, y - 14),  # drain lead
        _wire(x, y + 14, x, y + 30),  # source lead
    ]
    if family == FAMILY_JFET:
        parts.append(f'<line x1="{x}" y1="{y - 14}" x2="{x}" y2="{y + 14}" '
                     f'stroke="#17344b" stroke-width="4"/>')
        parts.append(_wire(x - 26, y, x, y))
    else:
        # gate plate แยกจาก channel (มี oxide)
        parts.append(f'<line x1="{x - 10}" y1="{y - 14}" x2="{x - 10}" y2="{y + 14}" '
                     f'stroke="#17344b" stroke-width="3"/>')
        parts.append(_wire(x - 26, y, x - 10, y))
        if family == FAMILY_DMOSFET:
            parts.append(f'<line x1="{x}" y1="{y - 14}" x2="{x}" y2="{y + 14}" '
                         f'stroke="#17344b" stroke-width="4"/>')
        else:  # e-MOSFET: channel ขาดเป็นท่อน (enhancement)
            for y1, y2 in ((y - 14, y - 6), (y - 4, y + 4), (y + 6, y + 14)):
                parts.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" '
                             f'stroke="#17344b" stroke-width="4"/>')
    return parts


def schematic_svg(family: str, method: str, values: dict[str, float]) -> str:
    vdd = values.get("vdd", 0.0)
    rd = values.get("rd", 0.0)
    rs = values.get("rs", 0.0)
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
            _resistor_v(MAIN_X, 60, 100),
            _wire(MAIN_X, 100, MAIN_X, FET_Y - 30),
            _label(MAIN_X + 16, 84, f"RD = {fmt_ohm(rd)}", "start"),
        ]
    else:
        parts.append(_wire(MAIN_X, 40, MAIN_X, FET_Y - 30))

    parts += _fet_symbol(family, MAIN_X, FET_Y)
    parts.append(_label(MAIN_X, 295, family_label))

    # RS ระหว่าง Source กับกราวด์
    if rs > 0:
        parts += [
            _wire(MAIN_X, FET_Y + 30, MAIN_X, FET_Y + 40),
            _resistor_v(MAIN_X, FET_Y + 40, FET_Y + 80),
            _wire(MAIN_X, FET_Y + 80, MAIN_X, FET_Y + 95),
            _ground(MAIN_X, FET_Y + 95),
            _label(MAIN_X + 16, FET_Y + 64, f"RS = {fmt_ohm(rs)}", "start"),
        ]
    else:
        parts += [_wire(MAIN_X, FET_Y + 30, MAIN_X, FET_Y + 95), _ground(MAIN_X, FET_Y + 95)]

    # Gate ต่อตาม Bias Method
    parts.append(_wire(MAIN_X - 26, FET_Y, GATE_NODE_X, FET_Y))
    if method == bias.METHOD_FIXED:
        parts += [
            _wire(GATE_NODE_X, FET_Y, 188, FET_Y),
            f'<rect x="112" y="{FET_Y - 18}" width="76" height="36" fill="#fff" '
            f'stroke="#17344b" stroke-width="2" rx="6"/>',
            _label(150, FET_Y - 2, "VGG", weight="700"),
            _label(150, FET_Y + 12, fmt_v(vg, 1), size=11),
            _wire(150, FET_Y + 18, 150, FET_Y + 55),
            _ground(150, FET_Y + 55),
        ]
    elif method == bias.METHOD_SELF:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y + 10),
            _resistor_v(GATE_NODE_X, FET_Y + 10, FET_Y + 50),
            _wire(GATE_NODE_X, FET_Y + 50, GATE_NODE_X, FET_Y + 65),
            _ground(GATE_NODE_X, FET_Y + 65),
            _label(GATE_NODE_X + 14, FET_Y + 33, "RG", "start"),
        ]
    elif method == bias.METHOD_DIVIDER:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y - 30),
            _resistor_v(GATE_NODE_X, FET_Y - 70, FET_Y - 30),
            _wire(GATE_NODE_X, FET_Y - 70, GATE_NODE_X, 40),
            _dot(GATE_NODE_X, 40),
            _label(GATE_NODE_X + 14, FET_Y - 47, f"R1 = {fmt_ohm(r1)}", "start"),
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y + 20),
            _resistor_v(GATE_NODE_X, FET_Y + 20, FET_Y + 60),
            _wire(GATE_NODE_X, FET_Y + 60, GATE_NODE_X, FET_Y + 75),
            _ground(GATE_NODE_X, FET_Y + 75),
            _label(GATE_NODE_X + 14, FET_Y + 43, f"R2 = {fmt_ohm(r2)}", "start"),
        ]
    elif method == bias.METHOD_FEEDBACK:
        parts += [
            _wire(GATE_NODE_X, FET_Y, GATE_NODE_X, FET_Y - 20),
            _resistor_v(GATE_NODE_X, FET_Y - 50, FET_Y - 20),
            _wire(GATE_NODE_X, FET_Y - 50, GATE_NODE_X, FET_Y - 60),
            _wire(GATE_NODE_X, FET_Y - 60, MAIN_X, FET_Y - 60),
            _dot(MAIN_X, FET_Y - 60),
            _label(GATE_NODE_X - 14, FET_Y - 33, "RG", "end"),
        ]
    else:
        raise ValueError(f"ไม่รู้จักวิธีไบอัส: {method!r}")

    parts.append("</svg>")
    return "\n".join(parts)
