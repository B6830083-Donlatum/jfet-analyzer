import re
import unittest

from fet_analyzer import bias, schematics
from fet_analyzer.device import FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET


def draw(case_id, **values):
    case = bias.get_case(case_id)
    svg = schematics.schematic_svg(case.family, case.method, values)
    return case, svg


def battery_plate_widths(svg):
    group = re.search(r'<g class="battery">(.*?)</g>', svg, re.S).group(1)
    widths = []
    for x1, y1, x2, y2 in re.findall(
            r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"', group):
        if y1 == y2:  # แผ่นแบตเตอรี่ (เส้นแนวนอน)
            widths.append(abs(float(x2) - float(x1)))
    return widths


class TestSchematic(unittest.TestCase):
    def test_svg_and_device_attributes(self):
        for case_id in bias.CASES:
            case, svg = draw(case_id)
            self.assertTrue(svg.startswith("<svg"))
            self.assertIn(f'data-device="{case.family}"', svg)
            self.assertIn(f'data-bias="{case.method}"', svg)

    def test_self_bias_has_rs_and_rg(self):
        _, svg = draw("EE02", vdd=15, rd=2000, rs=1000)
        self.assertIn("RS", svg)
        self.assertIn("RG", svg)
        self.assertIn("1 kΩ", svg)

    def test_divider_has_r1_r2(self):
        _, svg = draw("EE03", vdd=15, rd=1000, rs=1000, r1=400000, r2=100000)
        self.assertIn("R1", svg)
        self.assertIn("R2", svg)
        self.assertIn("100 kΩ", svg)

    def test_feedback_gate_tied_to_drain(self):
        _, svg = draw("EE09", vdd=12, rd=2000)
        self.assertIn("RG", svg)

    def test_fixed_bias_has_gate_supply(self):
        _, svg = draw("EE01", vdd=15, rd=2000, vg=-1)
        self.assertIn("VGG", svg)

    def test_device_symbols_differ(self):
        jfet = schematics.schematic_svg(FAMILY_JFET, bias.METHOD_SELF, {"vdd": 15, "rd": 2000, "rs": 1000})
        dmos = schematics.schematic_svg(FAMILY_DMOSFET, bias.METHOD_SELF, {"vdd": 15, "rd": 2000, "rs": 1000})
        emos = schematics.schematic_svg(FAMILY_EMOSFET, bias.METHOD_DIVIDER,
                                        {"vdd": 15, "rd": 2000, "rs": 500, "r1": 200000, "r2": 100000})
        self.assertNotEqual(jfet, dmos)
        self.assertIn("e-MOSFET", emos)

    def test_fet_pins_labelled(self):
        _, svg = draw("EE02", vdd=15, rd=2000, rs=1000)
        for pin in ("G", "D", "S"):
            self.assertIn(f">{pin}<", svg)

    def test_resistors_are_zigzag_polylines(self):
        _, svg = draw("EE03", vdd=15, rd=1000, rs=1000, r1=400000, r2=100000)
        self.assertEqual(svg.count('class="resistor"'), 4)  # RD, RS, R1, R2

    def test_vgg_drawn_as_battery(self):
        _, svg = draw("EE01", vdd=15, rd=2000, vg=-1)
        self.assertIn('class="battery"', svg)

    def test_battery_polarity_follows_vgg_sign(self):
        # VGG ติดลบ: ขั้วบวก (แผ่นยาว) อยู่ด้านล่าง ฝั่งกราวด์
        _, svg = draw("EE01", vdd=15, rd=2000, vg=-1)
        widths = battery_plate_widths(svg)
        self.assertLess(widths[0], widths[1])
        # VGG บวก: ขั้วบวก (แผ่นยาว) อยู่ด้านบน ฝั่ง Gate
        _, svg = draw("EE04", vdd=15, rd=500, vg=1)
        widths = battery_plate_widths(svg)
        self.assertGreater(widths[0], widths[1])

    def test_rg_value_shown_when_given(self):
        _, svg = draw("EE02", vdd=15, rd=1000, rs=1000, rg=1000000)
        self.assertIn("1 MΩ", svg)


if __name__ == "__main__":
    unittest.main()
