import unittest

from fet_analyzer.report import equation_lines
from fet_analyzer.solver import solve_q_point
from support import make_circuit


def texts(lines):
    return "\n".join(line.text for line in lines)


class TestEquationLines(unittest.TestCase):
    def test_self_bias_lines(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4)
        lines = equation_lines(case, solve_q_point(case))
        joined = texts(lines)
        self.assertIn("2.000 mA", joined)
        self.assertIn("-2.000 V", joined)
        self.assertIn("9.000 V", joined)
        labels = [line.label for line in lines]
        self.assertTrue(any("สมการอุปกรณ์" in label for label in labels))
        self.assertTrue(any("Self-Bias" in label or "ไบอัส" in label for label in labels))

    def test_emos_uses_square_law(self):
        case = make_circuit("EE07", vdd=15, vg=4, rd=2, vt=2, k=1)
        joined = texts(equation_lines(case, solve_q_point(case)))
        self.assertIn("mA/V²", joined)
        self.assertIn("4.000 mA", joined)

    def test_divider_shows_gate_voltage(self):
        case = make_circuit("EE03", vdd=15, rd=1, rs=1, r1=400, r2=100, idss=8, vp=-4)
        joined = texts(equation_lines(case, solve_q_point(case)))
        self.assertIn("3.000 V", joined)

    def test_cutoff_line(self):
        case = make_circuit("EE07", vdd=15, vg=1, rd=2, vt=2, k=1)
        joined = texts(equation_lines(case, solve_q_point(case)))
        self.assertIn("Cutoff", joined)

    def test_error_result_has_no_lines(self):
        case = make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=2)
        self.assertEqual(equation_lines(case, solve_q_point(case)), ())


if __name__ == "__main__":
    unittest.main()
