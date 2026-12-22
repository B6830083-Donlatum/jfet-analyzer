import unittest

from app import app


class TestIndexPage(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def get(self, query=""):
        response = self.client.get("/" + query)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_default_page_shows_ee02_result(self):
        html = self.get()
        self.assertIn("FET Bias & Q-Point Analyzer", html)
        self.assertIn("EE02", html)
        self.assertIn("2.000 mA", html)
        self.assertIn("Saturation", html)

    def test_emos_fixed_case(self):
        html = self.get("?case=EE07&vdd=15&vg=4&rd=2&vt=2&k=1")
        self.assertIn("4.000 mA", html)

    def test_bad_number_shows_thai_error(self):
        html = self.get("?case=EE02&vdd=abc&rd=2&rs=1&idss=8&vp=-4")
        self.assertIn("VDD", html)
        self.assertIn("ตัวเลข", html)

    def test_invalid_idss_shows_error(self):
        html = self.get("?case=EE02&vdd=15&rd=2&rs=1&idss=-8&vp=-4")
        self.assertIn("IDSS", html)

    def test_non_finite_value_is_rejected_not_marked_valid(self):
        html = self.get("?case=EE02&vdd=nan&rd=2&rs=1&idss=8&vp=-4")
        self.assertIn("VDD", html)
        self.assertIn("ตัวเลข", html)
        self.assertNotIn("ใช้งานได้ (Saturation)", html)

    def test_empty_field_is_rejected_not_silently_defaulted(self):
        html = self.get("?case=EE02&vdd=&rd=2&rs=1&idss=8&vp=-4")
        self.assertIn("VDD", html)
        self.assertIn("ว่าง", html)

    def test_rg_note_present(self):
        html = self.get()
        self.assertIn("RG ไม่มีผลต่อ DC", html)
        self.assertIn("VGS = VG − VS", html)

    def test_result_panel_shows_extra_values(self):
        html = self.get()
        self.assertIn("18.000 mW", html)          # PD = VDSQ × IDQ
        self.assertIn("2.000 V", html)            # VDS(min)
        self.assertIn("อิ่มตัว", html)             # Region ภาษาไทย
        self.assertIn("VP = -4.000 V", html)      # พารามิเตอร์อุปกรณ์
        self.assertIn("IDSS = 8.000 mA", html)

    def test_rg_field_shown_for_self_bias(self):
        self.assertIn('name="rg"', self.get())

    def test_rg_field_absent_for_fixed_bias(self):
        self.assertNotIn('name="rg"', self.get("?case=EE07"))

    def test_rg_does_not_change_q(self):
        base = self.get("?case=EE02&rg=1000")
        changed = self.get("?case=EE02&rg=470")
        self.assertIn("2.000 mA", base)
        self.assertIn("2.000 mA", changed)

    def test_case_needs_match_defaults(self):
        from app import CASE_DEFAULTS
        from fet_analyzer.bias import CASES
        for case_id, case in CASES.items():
            self.assertEqual(set(case.needs), set(CASE_DEFAULTS[case_id]), case_id)


class TestGraphsAndSchematic(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def get(self, query=""):
        response = self.client.get("/" + query)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_page_contains_graphs_and_schematic(self):
        html = self.get()
        self.assertGreaterEqual(html.count("<svg"), 3)  # transfer + load line + schematic
        self.assertIn("VGS (V)", html)
        self.assertIn("VDS (V)", html)

    def test_error_hides_graphs(self):
        html = self.get("?case=EE02&vdd=15&rd=2&rs=1&idss=8&vp=2")
        self.assertNotIn("VDS (V)", html)
        self.assertIn("VP", html)

    def test_preset_links_exist(self):
        html = self.get()
        for case_id in ("EE01", "EE09"):
            self.assertIn(f"case={case_id}", html)

    def test_parameter_change_updates_rendered_value(self):
        base = self.get("?case=EE02&vdd=15&rd=2&rs=1&idss=8&vp=-4")
        changed = self.get("?case=EE02&vdd=15&rd=2&rs=2&idss=8&vp=-4")
        self.assertIn("2.000 mA", base)
        self.assertIn("1.219 mA", changed)


if __name__ == "__main__":
    unittest.main()
