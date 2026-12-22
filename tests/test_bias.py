import unittest

from fet_analyzer import bias
from fet_analyzer.device import FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET


class TestCaseRegistry(unittest.TestCase):
    def test_all_nine_cases_exist(self):
        self.assertEqual(sorted(bias.CASES), [f"EE0{i}" for i in range(1, 10)])

    def test_expected_family_and_method(self):
        expected = {
            "EE01": (FAMILY_JFET, bias.METHOD_FIXED),
            "EE02": (FAMILY_JFET, bias.METHOD_SELF),
            "EE03": (FAMILY_JFET, bias.METHOD_DIVIDER),
            "EE04": (FAMILY_DMOSFET, bias.METHOD_FIXED),
            "EE05": (FAMILY_DMOSFET, bias.METHOD_SELF),
            "EE06": (FAMILY_DMOSFET, bias.METHOD_DIVIDER),
            "EE07": (FAMILY_EMOSFET, bias.METHOD_FIXED),
            "EE08": (FAMILY_EMOSFET, bias.METHOD_DIVIDER),
            "EE09": (FAMILY_EMOSFET, bias.METHOD_FEEDBACK),
        }
        for case_id, (family, method) in expected.items():
            case = bias.get_case(case_id)
            self.assertEqual((case.family, case.method), (family, method))

    def test_cases_for_family(self):
        self.assertEqual(len(bias.cases_for(FAMILY_JFET)), 3)
        self.assertEqual(len(bias.cases_for(FAMILY_EMOSFET)), 3)

    def test_unknown_case(self):
        with self.assertRaises(KeyError):
            bias.get_case("XX99")


class TestBiasLine(unittest.TestCase):
    def test_divider_gate_voltage(self):
        self.assertAlmostEqual(bias.divider_gate_voltage(15.0, 400e3, 100e3), 3.0)
        self.assertAlmostEqual(bias.divider_gate_voltage(15.0, 200e3, 100e3), 5.0)

    def test_fixed_line(self):
        self.assertEqual(bias.bias_line(bias.METHOD_FIXED, vdd_v=15, vg_v=-1), (-1.0, 0.0))

    def test_self_line(self):
        self.assertEqual(bias.bias_line(bias.METHOD_SELF, vdd_v=15, rs_ohm=1000), (0.0, 1000.0))

    def test_divider_line(self):
        a, b = bias.bias_line(bias.METHOD_DIVIDER, vdd_v=15, rs_ohm=1000, r1_ohm=400e3, r2_ohm=100e3)
        self.assertAlmostEqual(a, 3.0)
        self.assertEqual(b, 1000.0)

    def test_feedback_line(self):
        self.assertEqual(
            bias.bias_line(bias.METHOD_FEEDBACK, vdd_v=12, rd_ohm=2000, rs_ohm=500),
            (12.0, 2500.0),
        )


class TestNodeVoltages(unittest.TestCase):
    def test_self_bias_nodes(self):
        nodes = bias.node_voltages(bias.METHOD_SELF, vdd_v=15, rd_ohm=2000, rs_ohm=1000, id_a=0.002)
        self.assertEqual(nodes["vg"], 0.0)
        self.assertAlmostEqual(nodes["vs"], 2.0)
        self.assertAlmostEqual(nodes["vd"], 11.0)

    def test_divider_gate(self):
        nodes = bias.node_voltages(bias.METHOD_DIVIDER, vdd_v=15, rd_ohm=1000, rs_ohm=1000,
                                   r1_ohm=400e3, r2_ohm=100e3, id_a=0.002)
        self.assertAlmostEqual(nodes["vg"], 3.0)

    def test_feedback_gate_equals_drain(self):
        nodes = bias.node_voltages(bias.METHOD_FEEDBACK, vdd_v=12, rd_ohm=2000, rs_ohm=0, id_a=0.004)
        self.assertAlmostEqual(nodes["vg"], nodes["vd"])
        self.assertAlmostEqual(nodes["vd"], 4.0)

    def test_vgs_consistency_vg_minus_vs(self):
        for method, kwargs in (
            (bias.METHOD_FIXED, dict(vdd_v=15, vg_v=-1, rd_ohm=2000)),
            (bias.METHOD_SELF, dict(vdd_v=15, rd_ohm=2000, rs_ohm=1000)),
            (bias.METHOD_DIVIDER, dict(vdd_v=15, rd_ohm=1000, rs_ohm=1000, r1_ohm=400e3, r2_ohm=100e3)),
            (bias.METHOD_FEEDBACK, dict(vdd_v=12, rd_ohm=2000)),
        ):
            id_a = 0.002
            a, b = bias.bias_line(method, **kwargs)
            nodes = bias.node_voltages(method, id_a=id_a, **kwargs)
            self.assertAlmostEqual(nodes["vg"] - nodes["vs"], a - b * id_a)


if __name__ == "__main__":
    unittest.main()
