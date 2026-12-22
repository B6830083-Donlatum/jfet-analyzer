import unittest

from fet_analyzer.device import FAMILY_EMOSFET
from fet_analyzer.solver import (
    REGION_OHMIC, REGION_SATURATION, STATUS_CUTOFF, STATUS_VALID, STATUS_WARNING,
    solve_q_point,
)
from support import make_circuit


class TestJfetDmosfetCases(unittest.TestCase):
    def test_ee02_jfet_self_bias(self):
        r = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertEqual(r.region, REGION_SATURATION)
        self.assertAlmostEqual(r.idq_a, 0.002, places=9)
        self.assertAlmostEqual(r.vgsq_v, -2.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 9.0, places=9)
        self.assertAlmostEqual(r.vs_v, 2.0, places=9)
        self.assertAlmostEqual(r.vd_v, 11.0, places=9)

    def test_ee01_jfet_fixed(self):
        r = solve_q_point(make_circuit("EE01", vdd=15, vg=-1, rd=2, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.0045, places=9)
        self.assertAlmostEqual(r.vgsq_v, -1.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 6.0, places=9)

    def test_ee03_jfet_divider_picks_physical_root(self):
        r = solve_q_point(make_circuit("EE03", vdd=15, rd=1, rs=1, r1=400, r2=100, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.0041270, places=5)   # ไม่ใช่ราก ≈11.873 mA
        self.assertAlmostEqual(r.vgsq_v, -1.1270, places=4)
        self.assertAlmostEqual(r.vdsq_v, 6.7460, places=4)
        self.assertAlmostEqual(r.vg_v, 3.0, places=9)

    def test_ee04_dmos_fixed_positive_vgs(self):
        r = solve_q_point(make_circuit("EE04", vdd=15, vg=1, rd=0.5, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.0125, places=9)
        self.assertAlmostEqual(r.vgsq_v, 1.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 8.75, places=9)

    def test_ee05_dmos_self_bias(self):
        r = solve_q_point(make_circuit("EE05", vdd=15, rd=1, rs=1, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.002, places=9)
        self.assertAlmostEqual(r.vdsq_v, 11.0, places=9)

    def test_ee06_dmos_divider(self):
        r = solve_q_point(make_circuit("EE06", vdd=15, rd=0.5, rs=0.2, r1=400, r2=100, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.011266, places=5)
        self.assertAlmostEqual(r.vgsq_v, 0.7468, places=3)

    def test_jfet_cutoff_from_fixed_bias(self):
        r = solve_q_point(make_circuit("EE01", vdd=15, vg=-5, rd=2, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_CUTOFF)
        self.assertEqual(r.idq_a, 0.0)

    def test_region_warning_when_vds_too_low(self):
        r = solve_q_point(make_circuit("EE02", vdd=6, rd=2, rs=1, idss=8, vp=-4))
        self.assertEqual(r.status, STATUS_WARNING)
        self.assertEqual(r.region, REGION_OHMIC)
        self.assertAlmostEqual(r.vdsq_v, 0.0, places=9)

    def test_ee02_reports_vds_min_and_power(self):
        r = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4))
        self.assertAlmostEqual(r.vds_min_v, 2.0, places=9)
        self.assertAlmostEqual(r.pd_w, 0.018, places=9)  # 9 V × 2 mA

    def test_cutoff_power_is_zero(self):
        r = solve_q_point(make_circuit("EE01", vdd=15, vg=-5, rd=2, idss=8, vp=-4))
        self.assertEqual(r.pd_w, 0.0)
        self.assertIsNone(r.vds_min_v)


class TestEmosfetCases(unittest.TestCase):
    def test_ee07_emos_fixed(self):
        r = solve_q_point(make_circuit("EE07", vdd=15, vg=4, rd=2, vt=2, k=1))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.004, places=9)
        self.assertAlmostEqual(r.vgsq_v, 4.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 7.0, places=9)

    def test_ee08_emos_divider(self):
        r = solve_q_point(make_circuit("EE08", vdd=15, rd=2, rs=0.5, r1=200, r2=100, vt=2, k=0.5))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.002, places=9)
        self.assertAlmostEqual(r.vgsq_v, 4.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 10.0, places=9)
        self.assertAlmostEqual(r.vg_v, 5.0, places=9)

    def test_ee09_emos_feedback(self):
        r = solve_q_point(make_circuit("EE09", vdd=12, rd=2, vt=2, k=1))
        self.assertEqual(r.status, STATUS_VALID)
        self.assertAlmostEqual(r.idq_a, 0.004, places=9)
        self.assertAlmostEqual(r.vgsq_v, 4.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 4.0, places=9)

    def test_emos_cutoff_below_threshold(self):
        r = solve_q_point(make_circuit("EE07", vdd=15, vg=1, rd=2, vt=2, k=1))
        self.assertEqual(r.status, STATUS_CUTOFF)
        self.assertEqual(r.idq_a, 0.0)
        self.assertAlmostEqual(r.vdsq_v, 15.0, places=9)


if __name__ == "__main__":
    unittest.main()
