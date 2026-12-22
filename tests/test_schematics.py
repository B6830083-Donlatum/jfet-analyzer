import unittest

from fet_analyzer import bias, schematics
from fet_analyzer.device import FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET


def draw(case_id, **values):
    case = bias.get_case(case_id)
    svg = schematics.schematic_svg(case.family, case.method, values)
    return case, svg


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


if __name__ == "__main__":
    unittest.main()
