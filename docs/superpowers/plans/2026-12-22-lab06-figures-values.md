# Lab 06 Increment — ค่าที่จำเป็นและรูปภาพมาตรฐาน Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เพิ่มค่าทางวิศวกรรมที่จำเป็น (VDS(min), PD, พารามิเตอร์อุปกรณ์, Region ไทย, ช่อง RG) และยกระดับกราฟ/Schematic ให้ใช้สัญลักษณ์และคำอธิบายมาตรฐานสากล โดยไม่เปลี่ยนฟิสิกส์ของ solver

**Architecture:** ต่อยอดจาก increment แรก: `solver.QPointResult` เก็บค่าเพิ่ม, `charts.Chart` มี annotation/equation, `schematics` วาดสัญลักษณ์มาตรฐาน, `app.py` แปลงหน่วย/ป้ายภาษาไทยที่จุดเดียว

**Tech Stack:** Python 3, Flask, Jinja2, unittest, inline SVG

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-figures-values-design.md` (อ่านคู่กับแผนนี้)

## Global Constraints

- ห้ามแก้ค่าอ้างอิง 9 กรณี หรือสมการใน solver (เพิ่มเฉพาะ field ที่คำนวณจากค่าที่มีอยู่)
- test เดิมทุกไฟล์ต้องผ่านโดยไม่ถูกแก้ assertion ยกเว้นที่ระบุในแผน
- หน่วย UI: V, kΩ, mA, mA/V², mW; ภายใน SI
- ห้าม commit/push (เจ้าของ repo commit เองผ่าน GitHub Desktop)
- รัน: `python -m unittest discover -s tests -v`

## Review Focus

1. ค่าใหม่ต้องมาจากผลคำนวณจริง (PD = VDSQ×IDQ) ไม่ใช่ hardcode
2. RG ต้องไม่มีผลต่อ Q (test ยืนยันว่าเปลี่ยน RG แล้ว IDQ เท่าเดิม)
3. กราฟต้องยังวาดจุด Q ถูกตำแหน่งเมื่อเพิ่ม annotation
4. Schematic ต้องไม่ใช้สัญลักษณ์เดียวกันระหว่าง JFET/d-MOSFET/e-MOSFET
5. Region ภาษาไทยต้องไม่กระทบ logic ของ status

---

### Task 1: ค่าเพิ่มใน QPointResult (`vds_min_v`, `pd_w`)

**Files:**
- Modify: `fet_analyzer/solver.py`
- Test: `tests/test_solver_cases.py` (เพิ่ม method)

**Interfaces:**
- Produces: `QPointResult.vds_min_v: float | None` (VDS ต่ำสุดที่ยังคง Saturation = VGSQ − VP/VT; None เมื่อ cutoff/error), `QPointResult.pd_w: float | None` (กำลังสูญเสีย VDSQ·IDQ หน่วย W; 0.0 เมื่อ cutoff)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน** (เพิ่มใน `TestJfetDmosfetCases`)

```python
    def test_ee02_reports_vds_min_and_power(self):
        r = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, idss=8, vp=-4))
        self.assertAlmostEqual(r.vds_min_v, 2.0, places=9)
        self.assertAlmostEqual(r.pd_w, 0.018, places=9)  # 9 V × 2 mA

    def test_cutoff_power_is_zero(self):
        r = solve_q_point(make_circuit("EE01", vdd=15, vg=-5, rd=2, idss=8, vp=-4))
        self.assertEqual(r.pd_w, 0.0)
        self.assertIsNone(r.vds_min_v)
```

- [ ] **Step 2: รัน test ให้เห็น fail**

Run: `python -m unittest discover -s tests -p "test_solver_cases.py"`
Expected: FAIL `AttributeError: 'QPointResult' object has no attribute 'vds_min_v'`

- [ ] **Step 3: Implement** เพิ่ม field ท้าย dataclass `vds_min_v: float | None = None`, `pd_w: float | None = None`
  - Q-point branch: `vds_min_v=vds_min`, `pd_w=vdsq * idq`
  - Cutoff branch: `vds_min_v=None`, `pd_w=0.0`

- [ ] **Step 4: รัน test ให้ผ่าน** → `python -m unittest discover -s tests -v` Expected: PASS ทั้งหมด

---

### Task 2: หน่วย mW + UI (Region ไทย, พารามิเตอร์อุปกรณ์, ช่อง RG)

**Files:**
- Modify: `fet_analyzer/units.py`, `fet_analyzer/bias.py`, `fet_analyzer/solver.py` (`CircuitInput.rg_ohm`), `app.py`, `templates/index.html`, `tests/support.py`, `README.md`
- Test: `tests/test_units.py`, `tests/test_app.py`

**Interfaces:**
- Produces:
  - `units.fmt_mw(value_w: float, digits: int = 3) -> str` (เช่น `"18.000 mW"`)
  - `CircuitInput.rg_ohm: float = 0.0` (ใช้โดย schematic; solver ไม่ใช้ในสมการ)
  - `bias.CircuitCase.needs` ของ EE02/EE05/EE09 มี `"rg"`
  - `app.CASE_DEFAULTS` ของ EE02/EE05/EE09 มี `"rg": 1000.0`
  - `app.REGION_LABELS_TH: dict[str, str]` (`saturation` → `"อิ่มตัว (Saturation)"`, `ohmic` → `"โอห์มมิก (Ohmic)"`, `cutoff` → `"Cutoff"`)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_units.py` เพิ่ม:
```python
    def test_fmt_mw(self):
        self.assertEqual(units.fmt_mw(0.018), "18.000 mW")
```

`tests/test_app.py` เพิ่ม:
```python
    def test_result_panel_shows_extra_values(self):
        html = self.get()
        self.assertIn("18.000 mW", html)          # PD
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
```

- [ ] **Step 2: รัน test ให้เห็น fail**

Run: `python -m unittest discover -s tests -p "test_app.py"` และ `-p "test_units.py"`
Expected: FAIL (ไม่มี fmt_mw / ไม่มี rg / Region อังกฤษ)

- [ ] **Step 3: Implement**
  - `units.fmt_mw` = `f"{value_w * 1e3:.{digits}f} mW"`
  - `bias.CASES`: EE02/EE05/EE09 เพิ่ม `"rg"` ใน `needs`
  - `CircuitInput.rg_ohm: float = 0.0` + validate `rg ≥ 0` (`"RG ต้องไม่ติดลบ"`)
  - `app.CASE_DEFAULTS`: rg=1000.0 ใน EE02/EE05/EE09; `FIELD_LABELS["rg"]="RG"`, `FIELD_UNITS["rg"]="kΩ"`
  - `app.build_circuit`: ส่ง `rg_ohm=...`; `display_values`: เพิ่ม `vds_min`, `pd`; `device_line` ใน result dict: Shockley → `f"VP = {fmt_v(vp)} · IDSS = {fmt_ma(idss)}"`, e-MOS → `f"VT = {fmt_v(vt)} · K = {k:.3f} mA/V²"`
  - `templates/index.html`: แถว `VDS(min)`, `PD`, Region ผ่าน `region_labels`, บรรทัดพารามิเตอร์อุปกรณ์
  - `tests/support.py`: `make_circuit` รับ `rg` (kΩ → Ω)
  - README: หน่วยความต้านทานเพิ่ม `RG`

- [ ] **Step 4: รัน test ให้ผ่าน** → `python -m unittest discover -s tests -v` Expected: PASS ทั้งหมด

---

### Task 3: กราฟมาตรฐาน (minor grid, annotation จุดตัดแกน, สมการบนกราฟ)

**Files:**
- Modify: `fet_analyzer/charts.py`
- Test: `tests/test_charts.py`

**Interfaces:**
- Produces:
  - `Chart.annotations: tuple[tuple[float, float, str], ...]` (x, y ในหน่วยแสดงผล + ข้อความ)
  - `Chart.equations: tuple[str, ...]`
  - `render_chart_svg` วาด minor grid (4 เส้นย่อยต่อช่วง major), annotation และสมการ

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

เพิ่มใน `tests/test_charts.py`:
```python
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
```

- [ ] **Step 2: รัน test ให้เห็น fail**

Run: `python -m unittest discover -s tests -p "test_charts.py"`
Expected: FAIL `AttributeError: 'Chart' object has no attribute 'annotations'`

- [ ] **Step 3: Implement**
  - เพิ่ม field `annotations`/`equations` (มี default `()`)
  - `transfer_chart`: Shockley → `((vp, 0, "VP"), (0, idss_ma, "IDSS"))`, equation `"ID = IDSS(1 − VGS/VP)²"`; e-MOS → `((vt, 0, "VT"),)`, equation `"ID = K(VGS − VT)²"`
  - `load_line_chart`: `((vdd, 0, "VDD"), (0, id_max, "ID(max)"))`, equation `"VDS = VDD − ID(RD + RS)"`
  - `render_chart_svg`: minor grid 4 เส้นต่อช่วง (stroke `#f0f5f8`), วาด `equations` ใต้ title, วาด `annotations` เป็น `<text>` (anchor กลาง, offset 12px) โดยข้ามจุดนอกกรอบ

- [ ] **Step 4: รัน test ให้ผ่าน** → `python -m unittest discover -s tests -v` Expected: PASS ทั้งหมด

---

### Task 4: Schematic สัญลักษณ์มาตรฐาน

**Files:**
- Modify: `fet_analyzer/schematics.py`
- Test: `tests/test_schematics.py`

**Interfaces:**
- Produces: `schematic_svg(family, method, values)` เดิม แต่ SVG มี:
  - ขา `G`, `D`, `S` เป็น `<text>`
  - resistor เป็น `<polyline class="resistor">` (zigzag)
  - VGG เป็น `<g class="battery">`
  - ค่า RG แสดงเมื่อ `values["rg"] > 0`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน** (เพิ่มใน `TestSchematic`)

```python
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

    def test_rg_value_shown_when_given(self):
        _, svg = draw("EE02", vdd=15, rd=1000, rs=1000, rg=1000000)
        self.assertIn("1 MΩ", svg)
```

หมายเหตุ: `fmt_ohm(1e6)` ต้องได้ `"1 MΩ"` — ปรับ `units.fmt_ohm` ให้รองรับ mega (เพิ่ม case `>= 1e6` → `f"{value_ohm / 1e6:g} MΩ"`) พร้อม test:

`tests/test_units.py`:
```python
    def test_fmt_ohm_mega(self):
        self.assertEqual(units.fmt_ohm(1_000_000.0), "1 MΩ")
```

- [ ] **Step 2: รัน test ให้เห็น fail**

Run: `python -m unittest discover -s tests -p "test_schematics.py"` และ `-p "test_units.py"`
Expected: FAIL (ไม่มี class resistor / pin label / MΩ)

- [ ] **Step 3: Implement**
  - `units.fmt_ohm`: เพิ่มช่วง mega
  - `schematics`: เขียนใหม่เป็นสัญลักษณ์ตำรา:
    - `_resistor(...)` คืน `<polyline class="resistor">` zigzag + label ค่า
    - `_battery(x, y, label, value)` คืน `<g class="battery">` (แผ่นยาว/สั้น)
    - `_fet_symbol(family, x, y)`: ขา G/D/S พร้อม `<text>`; JFET = channel bar + gate arrow ชี้เข้า channel (N-channel); d-MOSFET = gate plate แยก + channel ต่อเนื่อง; e-MOSFET = gate plate + channel ขาด 3 ท่อน
    - คง `data-device` / `data-bias` และ label ตระกูลเดิม
  - ค่า RG รับจาก `values.get("rg", 0.0)` แสดง `RG = 1 MΩ` เมื่อ > 0

- [ ] **Step 4: รัน test ให้ผ่าน** → `python -m unittest discover -s tests -v` Expected: PASS ทั้งหมด

---

### Task 5: ตรวจรวม + อัปเดตเอกสารสั้น

**Files:**
- Modify: `README.md` (หน่วย `RG`, ค่าที่แสดงเพิ่ม), `docs/validation.md` (หมายเหตุผลเว็บรอบสอง)

- [ ] **Step 1: อัปเดต README** ตารางหน่วยเพิ่ม `RG` และบรรทัดค่าที่แสดง (`VDS(min)`, `PD`)
- [ ] **Step 2: อัปเดต validation.md** หมายเหตุว่าหน้าเว็บแสดง `VDS(min)/PD/Region ไทย` เพิ่มจากการรันจริง
- [ ] **Step 3: รัน suite ทั้งหมด** `python -m unittest discover -s tests -v` Expected: PASS ทั้งหมด
- [ ] **Step 4: Smoke test หน้าเว็บจริง** `python app.py` (background) แล้ว `Invoke-WebRequest http://127.0.0.1:5000/` Expected: HTTP 200; ปิด server
