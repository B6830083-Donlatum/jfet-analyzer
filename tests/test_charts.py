import re
import unittest

from fet_analyzer.charts import load_line_chart, render_chart_svg, transfer_chart
from fet_analyzer.device import FAMILY_EMOSFET
from fet_analyzer.solver import solve_q_point
from support import make_circuit, make_device


class TestTransferChart(unittest.TestCase):
    def setUp(self):
        self.case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        self.result = solve_q_point(self.case)
        self.chart = transfer_chart(self.case.device, self.result.bias_a_v,
                                    self.result.bias_b_ohm, self.result)

    def test_q_point_in_display_units(self):
        vgs, id_ma = self.chart.q_point
        self.assertAlmostEqual(vgs, -2.0, places=6)
        self.assertAlmostEqual(id_ma, 2.0, places=6)

    def test_device_curve_starts_at_vp(self):
        curve = self.chart.lines[0]
        self.assertAlmostEqual(curve.points[0][0], -4.0, places=6)
        self.assertAlmostEqual(curve.points[0][1], 0.0, places=6)

    def test_bias_line_starts_at_zero_current(self):
        bias_line = self.chart.lines[1]
        self.assertAlmostEqual(bias_line.points[0][0], 0.0, places=6)  # VGS = A = 0
        self.assertAlmostEqual(bias_line.points[0][1], 0.0, places=6)

    def test_x_range_covers_model_range(self):
        self.assertLessEqual(self.chart.x_range[0], -4.0)
        self.assertGreaterEqual(self.chart.x_range[1], 0.0)


class TestFixedBiasVerticalLine(unittest.TestCase):
    def test_vertical_bias_line(self):
        case = make_circuit("EE07", vdd=15, vg=4, rd=2, vt=2, k=1)
        result = solve_q_point(case)
        chart = transfer_chart(case.device, result.bias_a_v, result.bias_b_ohm, result)
        self.assertAlmostEqual(chart.lines[1].points[0][0], 4.0)
        self.assertAlmostEqual(chart.lines[1].points[1][0], 4.0)
        self.assertGreaterEqual(chart.x_range[1], 4.0)


class TestEmosChartRange(unittest.TestCase):
    def test_starts_at_zero(self):
        dev = make_device(FAMILY_EMOSFET, vt_v=2.0, k_ma_v2=1.0)
        case = make_circuit("EE07", vdd=15, vg=4, rd=2, vt=2, k=1)
        chart = transfer_chart(dev, 4.0, 0.0, solve_q_point(case))
        self.assertEqual(chart.x_range[0], 0.0)


class TestLoadLine(unittest.TestCase):
    def test_endpoints(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        chart = load_line_chart(case.vdd_v, case.rd_ohm, case.rs_ohm, solve_q_point(case))
        pts = chart.lines[0].points
        self.assertAlmostEqual(pts[0][0], 15.0)
        self.assertAlmostEqual(pts[0][1], 0.0)
        self.assertAlmostEqual(pts[1][0], 0.0)
        self.assertAlmostEqual(pts[1][1], 5.0)  # VDD/(RD+RS) = 15/3k = 5 mA
        self.assertAlmostEqual(chart.q_point[0], 9.0, places=6)
        self.assertAlmostEqual(chart.q_point[1], 2.0, places=6)


class TestRenderSvg(unittest.TestCase):
    def test_svg_structure(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        result = solve_q_point(case)
        chart = load_line_chart(case.vdd_v, case.rd_ohm, case.rs_ohm, result)
        svg = render_chart_svg(chart)
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("</svg>", svg)
        self.assertIn("VDS (V)", svg)
        self.assertIn("ID (mA)", svg)
        self.assertEqual(svg.count("<polyline"), len(chart.lines))
        self.assertIn("Q (9.00 V, 2.00 mA)", svg)

    def test_q_marker_inside_plot_area(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        result = solve_q_point(case)
        svg = render_chart_svg(transfer_chart(case.device, result.bias_a_v,
                                             result.bias_b_ohm, result))
        match = re.search(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg)
        self.assertIsNotNone(match)
        cx, cy = float(match.group(1)), float(match.group(2))
        self.assertTrue(0 <= cx <= 560 and 0 <= cy <= 380)


class TestAnnotations(unittest.TestCase):
    def test_transfer_intercepts_labelled(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        result = solve_q_point(case)
        chart = transfer_chart(case.device, result.bias_a_v, result.bias_b_ohm, result)
        texts = [text for _, _, text in chart.annotations]
        self.assertIn("VP", texts)
        self.assertIn("IDSS", texts)
        self.assertTrue(any("IDSS" in eq for eq in chart.equations))

    def test_emos_threshold_labelled(self):
        case = make_circuit("EE07", vdd=15, vg=4, rd=2, vt=2, k=1)
        result = solve_q_point(case)
        chart = transfer_chart(case.device, result.bias_a_v, result.bias_b_ohm, result)
        texts = [text for _, _, text in chart.annotations]
        self.assertIn("VT", texts)
        self.assertTrue(any("VT" in eq for eq in chart.equations))

    def test_load_line_intercepts_labelled(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        chart = load_line_chart(case.vdd_v, case.rd_ohm, case.rs_ohm, solve_q_point(case))
        texts = [text for _, _, text in chart.annotations]
        self.assertIn("VDD", texts)
        self.assertIn("ID(max)", texts)

    def test_svg_contains_annotations_and_equations(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        result = solve_q_point(case)
        chart = transfer_chart(case.device, result.bias_a_v, result.bias_b_ohm, result)
        svg = render_chart_svg(chart)
        self.assertIn("IDSS", svg)
        self.assertIn(chart.equations[0], svg)


if __name__ == "__main__":
    unittest.main()
