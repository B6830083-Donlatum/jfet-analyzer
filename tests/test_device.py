import unittest

from fet_analyzer.device import (
    FAMILY_DMOSFET, FAMILY_EMOSFET, FAMILY_JFET,
    DeviceParams, is_cutoff, min_vds_saturation, threshold_vgs,
    transfer_current, validate_device, vgs_in_model_range,
)


def jfet(idss=0.008, vp=-4.0):
    return DeviceParams(FAMILY_JFET, idss_a=idss, vp_v=vp)


def dmos(idss=0.008, vp=-4.0):
    return DeviceParams(FAMILY_DMOSFET, idss_a=idss, vp_v=vp)


def emos(vt=2.0, k=0.001):
    return DeviceParams(FAMILY_EMOSFET, vt_v=vt, k_a_v2=k)


class TestValidation(unittest.TestCase):
    def test_valid_jfet(self):
        self.assertEqual(validate_device(jfet()), [])

    def test_idss_must_be_positive(self):
        self.assertTrue(any("IDSS" in e for e in validate_device(jfet(idss=0.0))))

    def test_vp_must_be_negative(self):
        self.assertTrue(any("VP" in e for e in validate_device(jfet(vp=2.0))))

    def test_emos_requires_vt_and_k(self):
        errors = validate_device(emos(vt=0.0, k=0.0))
        self.assertTrue(any("VT" in e for e in errors))
        self.assertTrue(any("K" in e for e in errors))

    def test_unknown_family(self):
        self.assertTrue(validate_device(DeviceParams("bjt")))


class TestShockley(unittest.TestCase):
    def test_at_vgs_zero(self):
        self.assertAlmostEqual(transfer_current(jfet(), 0.0), 0.008)

    def test_at_vp_is_cutoff(self):
        self.assertEqual(transfer_current(jfet(), -4.0), 0.0)

    def test_below_vp_is_cutoff(self):
        self.assertEqual(transfer_current(jfet(), -5.0), 0.0)

    def test_midpoint(self):
        self.assertAlmostEqual(transfer_current(jfet(), -2.0), 0.002)

    def test_jfet_rejects_positive_vgs(self):
        with self.assertRaises(ValueError):
            transfer_current(jfet(), 1.0)

    def test_dmos_allows_positive_vgs(self):
        self.assertAlmostEqual(transfer_current(dmos(), 1.0), 0.0125)


class TestSquareLaw(unittest.TestCase):
    def test_above_threshold(self):
        self.assertAlmostEqual(transfer_current(emos(), 4.0), 0.004)

    def test_at_threshold_is_cutoff(self):
        self.assertEqual(transfer_current(emos(), 2.0), 0.0)

    def test_below_threshold_is_cutoff(self):
        self.assertEqual(transfer_current(emos(), 1.0), 0.0)


class TestRanges(unittest.TestCase):
    def test_threshold_values(self):
        self.assertEqual(threshold_vgs(jfet()), -4.0)
        self.assertEqual(threshold_vgs(emos()), 2.0)

    def test_jfet_range(self):
        self.assertTrue(vgs_in_model_range(jfet(), -2.0))
        self.assertTrue(vgs_in_model_range(jfet(), 0.0))
        self.assertFalse(vgs_in_model_range(jfet(), 0.5))
        self.assertFalse(vgs_in_model_range(jfet(), -5.0))

    def test_dmos_range_allows_positive(self):
        self.assertTrue(vgs_in_model_range(dmos(), 3.0))
        self.assertFalse(vgs_in_model_range(dmos(), -5.0))

    def test_emos_range(self):
        self.assertFalse(vgs_in_model_range(emos(), 2.0))
        self.assertTrue(vgs_in_model_range(emos(), 2.5))

    def test_cutoff(self):
        self.assertTrue(is_cutoff(jfet(), -4.0))
        self.assertFalse(is_cutoff(jfet(), -3.0))
        self.assertTrue(is_cutoff(emos(), 2.0))
        self.assertFalse(is_cutoff(emos(), 2.5))

    def test_min_vds_saturation(self):
        self.assertAlmostEqual(min_vds_saturation(jfet(), -2.0), 2.0)
        self.assertAlmostEqual(min_vds_saturation(emos(), 4.0), 2.0)


if __name__ == "__main__":
    unittest.main()
