import unittest

from fet_analyzer.device import FAMILY_EMOSFET, DeviceParams
from fet_analyzer.solver import (
    STATUS_ERROR, STATUS_WARNING, CircuitInput, solve_q_point,
)
from support import make_circuit


class TestInvalidInputs(unittest.TestCase):
    def test_vp_must_be_negative(self):
        r = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=2))
        self.assertEqual(r.status, STATUS_ERROR)
        self.assertIn("VP", r.message_th)

    def test_vdd_must_be_positive(self):
        r = solve_q_point(make_circuit("EE02", vdd=0, rd=2, rs=1, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_ERROR)
        self.assertIn("VDD", r.message_th)

    def test_divider_requires_r1_r2(self):
        r = solve_q_point(make_circuit("EE03", vdd=15, rd=1, rs=1, r1=0, r2=100, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_ERROR)
        self.assertIn("R1", r.message_th)

    def test_family_must_match_case(self):
        case = CircuitInput(case_id="EE02", vdd_v=15.0, rd_ohm=2000.0, rs_ohm=1000.0,
                            device=DeviceParams(FAMILY_EMOSFET, vt_v=2.0, k_a_v2=0.001))
        r = solve_q_point(case)
        self.assertEqual(r.status, STATUS_ERROR)
        self.assertIn("ชนิด FET", r.message_th)


class TestModelLimits(unittest.TestCase):
    def test_jfet_positive_vgs_is_not_silently_accepted(self):
        r = solve_q_point(make_circuit("EE01", vdd=15, vg=2, rd=2, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_ERROR)
        self.assertIn("ขอบเขตแบบจำลอง", r.message_th)

    def test_negative_vds_is_warning(self):
        r = solve_q_point(make_circuit("EE02", vdd=2, rd=2, rs=1, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_WARNING)

    def test_dmos_positive_vgs_is_allowed(self):
        r = solve_q_point(make_circuit("EE04", vdd=15, vg=1, rd=0.5, idss=8, vp=-4))
        self.assertEqual(r.status, "valid")


class TestSensitivityEr01(unittest.TestCase):
    def test_changing_rs_changes_q(self):
        base = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4))
        changed = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=2, idss=8, vp=-4))
        self.assertNotAlmostEqual(base.idq_a, changed.idq_a, places=6)
        self.assertAlmostEqual(changed.idq_a, 0.0012192, places=6)

    def test_changing_vdd_changes_vds(self):
        base = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4))
        changed = solve_q_point(make_circuit("EE02", vdd=12, rd=2, rs=1, idss=8, vp=-4))
        self.assertAlmostEqual(base.idq_a, changed.idq_a, places=9)  # ID ไม่ขึ้นกับ VDD
        self.assertNotAlmostEqual(base.vdsq_v, changed.vdsq_v, places=6)


if __name__ == "__main__":
    unittest.main()
