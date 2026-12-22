import unittest

from fet_analyzer import units


class TestConversions(unittest.TestCase):
    def test_ma_to_a(self):
        self.assertAlmostEqual(units.ma_to_a(8.0), 0.008)

    def test_a_to_ma(self):
        self.assertAlmostEqual(units.a_to_ma(0.002), 2.0)

    def test_kohm_to_ohm(self):
        self.assertAlmostEqual(units.kohm_to_ohm(1.0), 1000.0)

    def test_ohm_to_kohm(self):
        self.assertAlmostEqual(units.ohm_to_kohm(2000.0), 2.0)

    def test_k_ma_v2_to_a_v2(self):
        self.assertAlmostEqual(units.k_ma_v2_to_a_v2(1.0), 0.001)


class TestFormatting(unittest.TestCase):
    def test_fmt_v(self):
        self.assertEqual(units.fmt_v(-2.0), "-2.000 V")

    def test_fmt_ma(self):
        self.assertEqual(units.fmt_ma(0.002), "2.000 mA")

    def test_fmt_ohm_kilo(self):
        self.assertEqual(units.fmt_ohm(1000.0), "1 kΩ")

    def test_fmt_ohm_plain(self):
        self.assertEqual(units.fmt_ohm(200.0), "200 Ω")

    def test_fmt_ohm_mega(self):
        self.assertEqual(units.fmt_ohm(1_000_000.0), "1 MΩ")

    def test_fmt_mw(self):
        self.assertEqual(units.fmt_mw(0.018), "18.000 mW")


if __name__ == "__main__":
    unittest.main()
