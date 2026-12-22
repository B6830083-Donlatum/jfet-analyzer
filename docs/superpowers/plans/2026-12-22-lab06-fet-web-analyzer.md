# Lab 06 — FET Bias & Q-Point Analyzer (Web) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ต่อยอด repo Lab 5 (JFET CLI) เป็นเว็บแอป Flask ภาษาไทยที่วิเคราะห์ DC Q-point ของ 9 วงจร FET ไบอัส (EE01–EE09) พร้อมกราฟ Transfer×Bias, Drain Load Line, Schematic, สมการแทนค่า และสถานะ Valid/Cutoff/Warning/Error

**Architecture:** ทุก request เข้ามาทาง `app.py` (Flask, GET หน้าเดียว) → แปลงหน่วย UI (V, kΩ, mA, mA/V²) เป็น SI ที่จุดเดียว → `solver.solve_q_point` ใช้ `device` (สมการ FET) + `bias` (Bias Line `VGS = A − B·ID` และ registry EE01–EE09) → `report` สร้างสมการ และ `charts`/`schematics` สร้าง SVG → Jinja render ไม่มี state/cache ทุกค่ามาจาก input ปัจจุบัน

**Tech Stack:** Python 3, Flask, Jinja2, unittest, inline SVG (ไม่ใช้ JS ภายนอก / CDN)

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-web-analyzer-design.md` (อ่านคู่กับแผนนี้เสมอ)

## Global Constraints

- ใบงาน Lab 06: N-channel FET 3 ตระกูล (JFET, d-MOSFET, e-MOSFET), ครอบคลุม EE01–EE09 ครบ 9 วงจร
- หน่วย UI ตามใบงาน: V, kΩ, mA, K เป็น mA/V²; ภายใน SI (V, Ω, A, A/V²) แปลงที่จุดเดียว
- `VP = VGS(off) < 0` สำหรับ JFET/d-MOSFET; `IDSS > 0`; `VT > 0`; `K > 0`
- ข้อความ error/warning ที่ผู้ใช้เห็นเป็นภาษาไทย ระบุชื่อพารามิเตอร์
- **ห้าม commit / push** — เจ้าของ repo commit เองผ่าน GitHub Desktop (ขั้น "Commit" ใน template ถูกแทนด้วย checkpoint รัน test)
- ห้ามแก้หรือลบไฟล์เดิมใน `src/` และ `outputs/` (โค้ด Lab 5)
- Template ห้าม hardcode ตัวเลขผลลัพธ์ ทุกค่าที่แสดงต้องมาจาก `QPointResult`/ฟังก์ชัน Python
- คำสั่งทดสอบมาตรฐาน (รันจาก repo root): `python -m unittest discover -s tests -v`
- Dependency เพิ่มได้เฉพาะ Flask (`requirements.txt`)

## Review Focus

1. **สลับสมการผิดตระกูล** — e-MOSFET ต้องใช้ Square-law `ID = K(VGS−VT)²` ไม่ใช่ Shockley และเมื่อ `VGS ≤ VT` ต้องเป็น Cutoff (test: EE07/EE08, cutoff EE07 VG=1)
2. **JFET รับ VGS > 0 เงียบ ๆ** — ต้องไม่คืนกระแส; device ต้อง raise และ solver ต้องรายงาน error เมื่อ VGS นอกช่วง (test: device VGS=+1, solver EE01 VG=+2)
3. **จำกัด d-MOSFET ที่ VGS ≤ 0 ผิด** — d-MOSFET ทำงานที่ VGS บวกได้ (test: device VGS=+1 → 12.5 mA, EE04)
4. **เลือกรากผิด** — รากที่ VGS < VP ต้องถูกตัดทิ้ง ไม่ใช่คำตอบ Q (test: EE03 ได้ ≈4.127 mA ไม่ใช่ ≈11.873 mA)
5. **ประกาศ Valid ทั้งที่ไม่อยู่ใน Saturation** — `VDS < VGS−VP`(หรือ `−VT`) หรือ `VDS < 0` ต้องเป็น Warning (test: EE02 VDD=6 V และ VDD=2 V)
6. **หน่วยปนกัน (kΩ vs Ω, mA vs A)** เท่ากับผิด 1000 เท่า (test: units ทุกตัว + ตารางค่าอ้างอิง EE01–EE09)

---

### Task 1: โครงโปรเจกต์ + หน่วยและการแปลงหน่วย (`units`)

**Files:**
- Create: `requirements.txt`, `fet_analyzer/__init__.py`, `fet_analyzer/units.py`
- Test: `tests/test_units.py`

**Interfaces:**
- Consumes: ไม่มี
- Produces:
  - `units.ma_to_a(value_ma: float) -> float`
  - `units.a_to_ma(value_a: float) -> float`
  - `units.kohm_to_ohm(value_kohm: float) -> float`
  - `units.ohm_to_kohm(value_ohm: float) -> float`
  - `units.k_ma_v2_to_a_v2(value_ma_v2: float) -> float`
  - `units.fmt_v(value_v: float, digits: int = 3) -> str` e.g. `"-2.000 V"`
  - `units.fmt_ma(value_a: float, digits: int = 3) -> str` e.g. `"2.000 mA"`
  - `units.fmt_ohm(value_ohm: float) -> str` e.g. `"1 kΩ"`, `"200 Ω"`

- [ ] **Step 1: ตรวจสภาพแวดล้อม**

Run: `python --version` และ `python -c "import flask; print(flask.__version__)"`
Expected: Python 3.x; ถ้า Flask ยังไม่มีให้รัน `python -m pip install flask` แล้วสร้าง `requirements.txt` ด้วยบรรทัดเดียว `Flask>=3.0`

- [ ] **Step 2: เขียน test ที่ยังไม่ผ่าน**

`tests/test_units.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_units -v`
Expected: FAIL/ERROR `ModuleNotFoundError: No module named 'fet_analyzer'`

- [ ] **Step 4: สร้าง package และ implement `fet_analyzer/units.py`**

`fet_analyzer/__init__.py` = docstring package สั้น ๆ
`fet_analyzer/units.py` = ฟังก์ชันแปลงหน่วยคูณ/หารด้วย `1e3` และฟังก์ชัน format ตามตัวอย่างใน Interfaces (ใช้ f-string ทศนิยมคงที่, `fmt_ohm` ใช้ `:g` เมื่อแสดง kΩ/Ω)

- [ ] **Step 5: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_units -v`
Expected: PASS 9 tests

- [ ] **Step 6: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด (ยังไม่ commit)

---

### Task 2: แบบจำลองอุปกรณ์ 3 ตระกูล (`device`)

**Files:**
- Create: `fet_analyzer/device.py`
- Test: `tests/test_device.py`

**Interfaces:**
- Consumes: ไม่มี
- Produces:
  - ค่าคงที่ `FAMILY_JFET = "jfet"`, `FAMILY_DMOSFET = "dmosfet"`, `FAMILY_EMOSFET = "emosfet"`, `FAMILIES: tuple[str, ...]`
  - `DeviceParams(family: str, idss_a: float = 0.0, vp_v: float = 0.0, vt_v: float = 0.0, k_a_v2: float = 0.0)` (frozen dataclass)
  - `validate_device(dev: DeviceParams) -> list[str]` (ข้อความไทย; `[]` = ถูกต้อง)
  - `threshold_vgs(dev: DeviceParams) -> float` (VP หรือ VT)
  - `is_cutoff(dev: DeviceParams, vgs_v: float) -> bool` (`vgs <= threshold`)
  - `vgs_in_model_range(dev: DeviceParams, vgs_v: float) -> bool`
    (JFET: `VP ≤ vgs ≤ 0`; d-MOSFET: `vgs ≥ VP`; e-MOSFET: `vgs > VT`)
  - `transfer_current(dev: DeviceParams, vgs_v: float) -> float` (A; cutoff คืน `0.0`; JFET ที่ `vgs > 0` raise `ValueError`)
  - `min_vds_saturation(dev: DeviceParams, vgs_v: float) -> float` (`vgs − threshold`)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_device.py`:

```python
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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_device -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.device'`

- [ ] **Step 3: Implement `fet_analyzer/device.py`**

ตาม Interfaces ด้านบน: `validate_device` คืนข้อความไทยเช่น `"IDSS ต้องมากกว่า 0"`, `"VP (VGS(off)) ต้องเป็นค่าติดลบ สำหรับ N-channel"`, `"VT ต้องมากกว่า 0"`, `"K ต้องมากกว่า 0"`; `transfer_current` เรียก validate ก่อน (raise `ValueError` ถ้าไม่ผ่าน) แล้วแยกพฤติกรรมตาม family
JFET: cutoff → 0; `vgs > 0` → `raise ValueError("VGS > 0 อยู่นอกขอบเขตแบบจำลองของ N-channel JFET")`; อื่น ๆ → `idss*(1 − vgs/vp)**2`
d-MOSFET: cutoff → 0; อื่น ๆ → Shockley (บวกได้)
e-MOSFET: cutoff → 0; อื่น ๆ → `k*(vgs − vt)**2`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_device -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 3: ความสัมพันธ์ไบอัส + registry EE01–EE09 (`bias`)

**Files:**
- Create: `fet_analyzer/bias.py`
- Test: `tests/test_bias.py`

**Interfaces:**
- Consumes: `device.FAMILY_JFET`, `FAMILY_DMOSFET`, `FAMILY_EMOSFET`
- Produces:
  - `METHOD_FIXED = "fixed"`, `METHOD_SELF = "self"`, `METHOD_DIVIDER = "divider"`, `METHOD_FEEDBACK = "feedback"`, `METHODS`
  - `CircuitCase(case_id: str, family: str, method: str, label_th: str, needs: tuple[str, ...])` (frozen dataclass)
  - `CASES: dict[str, CircuitCase]` (EE01–EE09)
  - `get_case(case_id: str) -> CircuitCase` (raise `KeyError` ถ้าไม่รู้จัก)
  - `cases_for(family: str) -> list[CircuitCase]`
  - `divider_gate_voltage(vdd_v: float, r1_ohm: float, r2_ohm: float) -> float` (`VDD·R2/(R1+R2)`)
  - `bias_line(method: str, *, vdd_v: float, vg_v: float = 0.0, rd_ohm: float = 0.0, rs_ohm: float = 0.0, r1_ohm: float = 0.0, r2_ohm: float = 0.0) -> tuple[float, float]` คืน `(A, B)` ของ `VGS = A − B·ID`
  - `node_voltages(method: str, *, vdd_v: float, vg_v: float = 0.0, rd_ohm: float = 0.0, rs_ohm: float = 0.0, r1_ohm: float = 0.0, r2_ohm: float = 0.0, id_a: float) -> dict[str, float]` คืน `{"vg":..., "vs":..., "vd":...}`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_bias.py`:

```python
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
        self.assertAlmostEqual(nodes["vd"], 13.0)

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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_bias -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.bias'`

- [ ] **Step 3: Implement `fet_analyzer/bias.py`**

Registry `needs` ต่อ case:
`EE01 ("vdd","vg","rd","idss","vp")`, `EE02 ("vdd","rd","rs","idss","vp")`,
`EE03 ("vdd","rd","rs","r1","r2","idss","vp")`, `EE04 ("vdd","vg","rd","idss","vp")`,
`EE05 ("vdd","rd","rs","idss","vp")`, `EE06 ("vdd","rd","rs","r1","r2","idss","vp")`,
`EE07 ("vdd","vg","rd","vt","k")`, `EE08 ("vdd","rd","rs","r1","r2","vt","k")`,
`EE09 ("vdd","rd","vt","k")`
`bias_line`: fixed → `(vg, rs)`; self → `(0, rs)`; divider → `(divider_gate_voltage(...), rs)`; feedback → `(vdd, rd + rs)`; method อื่น raise `ValueError`
`node_voltages`: `vs = id*rs`, `vd = vdd − id*rd`, `vg` ตาม method (fixed = `vg_v`, self = 0, divider = gate voltage, feedback = `vd`)
`divider_gate_voltage` raise `ValueError` ถ้า `r1<0 or r2<0 or r1+r2<=0`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_bias -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 4: Solver แกนหลักสำหรับ Shockley (JFET/d-MOSFET)

**Files:**
- Create: `fet_analyzer/solver.py`
- Test: `tests/support.py`, `tests/test_solver_cases.py`

**Interfaces:**
- Consumes: `device.DeviceParams`, `device.is_cutoff`, `device.transfer_current`, `device.vgs_in_model_range`, `device.min_vds_saturation`, `device.validate_device`, `bias.get_case`, `bias.bias_line`, `bias.node_voltages`, `bias.METHOD_*`
- Produces:
  - `STATUS_VALID = "valid"`, `STATUS_CUTOFF = "cutoff"`, `STATUS_WARNING = "warning"`, `STATUS_ERROR = "error"`
  - `REGION_SATURATION = "saturation"`, `REGION_OHMIC = "ohmic"`, `REGION_CUTOFF = "cutoff"`
  - `CircuitInput(case_id: str, vdd_v: float, device: DeviceParams, vg_v: float = 0.0, rd_ohm: float = 0.0, rs_ohm: float = 0.0, r1_ohm: float = 0.0, r2_ohm: float = 0.0)` (frozen dataclass)
  - `QPointResult(status: str, region: str | None, message_th: str, idq_a: float | None, vgsq_v: float | None, vdsq_v: float | None, vg_v: float | None, vs_v: float | None, vd_v: float | None, roots_a: tuple[float, ...], bias_a_v: float, bias_b_ohm: float)` (frozen dataclass)
  - `validate_circuit(case: CircuitInput) -> list[str]`
  - `solve_q_point(case: CircuitInput) -> QPointResult`
  - `tests/support.py`: `make_device(family, *, idss_ma=0.0, vp_v=0.0, vt_v=0.0, k_ma_v2=0.0) -> DeviceParams` และ `make_circuit(case_id, **ui) -> CircuitInput` (ui: `vdd, vg, rd, rs, r1, r2` เป็น V/kΩ และ `idss, vt` mA, `k` mA/V²)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/support.py` (helper กลาง ใช้ต่อทุก task):

```python
"""Shared builders for tests: UI units in, SI models out."""

from fet_analyzer.bias import CASES
from fet_analyzer.device import DeviceParams
from fet_analyzer.solver import CircuitInput


def make_device(family, *, idss_ma=0.0, vp_v=0.0, vt_v=0.0, k_ma_v2=0.0):
    return DeviceParams(family=family, idss_a=idss_ma * 1e-3, vp_v=vp_v,
                        vt_v=vt_v, k_a_v2=k_ma_v2 * 1e-3)


def make_circuit(case_id, **ui):
    family = CASES[case_id].family
    dev = make_device(family, idss_ma=ui.pop("idss", 0.0), vp_v=ui.pop("vp", 0.0),
                      vt_v=ui.pop("vt", 0.0), k_ma_v2=ui.pop("k", 0.0))
    return CircuitInput(case_id=case_id, vdd_v=ui.pop("vdd", 0.0), device=dev,
                        vg_v=ui.pop("vg", 0.0), rd_ohm=ui.pop("rd", 0.0) * 1e3,
                        rs_ohm=ui.pop("rs", 0.0) * 1e3, r1_ohm=ui.pop("r1", 0.0) * 1e3,
                        r2_ohm=ui.pop("r2", 0.0) * 1e3)
```

`tests/test_solver_cases.py` (ส่วน Shockley):

```python
import unittest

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
        self.assertAlmostEqual(r.vd_v, 13.0, places=9)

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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest discover -s tests -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.solver'`

- [ ] **Step 3: Implement `fet_analyzer/solver.py` (ส่วน Shockley)**

- `validate_circuit`: case_id ต้องมีใน `CASES` (ไม่งั้น `"ไม่รู้จักรหัสวงจร: ..."`), family ของ device ต้องตรงกับ case (`"ชนิด FET ไม่ตรงกับวงจรที่เลือก"`), `vdd > 0` (`"VDD ต้องมากกว่า 0 V"`), `rd ≥ 0`, `rs ≥ 0`, divider ต้อง `r1 > 0 and r2 > 0` (`"R1 และ R2 ต้องมากกว่า 0"`) + `device.validate_device`
- `solve_q_point`:
  1. ถ้า `validate_circuit` มี error → คืน `QPointResult(status=STATUS_ERROR, region=None, message_th="; ".join(errors), ค่าตัวเลขเป็น None, roots_a=(), bias_a_v=0.0, bias_b_ohm=0.0)`
  2. `a, b = bias.bias_line(...)` ด้วยค่าจาก case
  3. ถ้า `device.is_cutoff(dev, a)` → cutoff result: `idq=0`, `vgsq=a`, `vdsq=vdd`, nodes จาก `node_voltages(id_a=0)`, `roots_a=(0.0,)`, message ไทยอธิบายว่า VGS ไม่ถึงเกณฑ์นำกระแส
  4. ถ้า `b == 0`: ถ้า `not vgs_in_model_range(dev, a)` → error (`"VGS = ... V อยู่นอกขอบเขตแบบจำลอง"`) มิฉะนั้น `raw = [transfer_current(dev, a)]`
     ถ้า `b > 0`: quadratic Shockley `u = 1 − a/vp`, `w = b/vp`, `qa = IDSS·w²`, `qb = 2·IDSS·u·w − 1`, `qc = IDSS·u²`; `disc = qb² − 4·qa·qc`; ถ้า `disc < 0` → ไม่มีราก; ไม่งั้นราก `(−qb ± √disc)/(2qa)`
  5. กรองราก: `id >= -1e-12` และ `vgs_in_model_range(dev, a − b·id)` (clamp `id` เป็น `0.0` ถ้าติดลบเล็กน้อย)
  6. ถ้าไม่มีรากผ่าน → `STATUS_ERROR` พร้อม message ไทยแยกกรณี "ไม่มีจุดตัดจริง" / "จุดตัดอยู่นอกขอบเขตแบบจำลอง"
  7. `idq = min(valid)`, `vgsq = a − b·idq`, nodes = `node_voltages(...)`, `vdsq = vd − vs`
  8. Region: `vdsq < 0` → warning (message ระบุ VDS ติดลบ); `vdsq < min_vds_saturation(dev, vgsq)` → warning Ohmic; ผ่าน → valid Saturation พร้อมตัวเลขใน message
  9. ถ้ามีหลายรากผ่าน เติมข้อความ "(พบจุดตัดมากกว่าหนึ่งจุด เลือกจุดที่ ID ต่ำกว่า)"

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด (task 4 ชุด Shockley)

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 5: Solver รองรับ e-MOSFET (Square-law)

**Files:**
- Modify: `fet_analyzer/solver.py` (เพิ่ม branch e-MOSFET)
- Test: `tests/test_solver_cases.py` (เพิ่ม class ใหม่)

**Interfaces:**
- Consumes: ทุกอย่างจาก Task 4 + `device.FAMILY_EMOSFET`
- Produces: `solve_q_point` ทำงานครบ 3 ตระกูล (signature เดิม)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

เพิ่มใน `tests/test_solver_cases.py`:

```python
from fet_analyzer.device import FAMILY_EMOSFET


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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_solver_cases.TestEmosfetCases -v`
Expected: FAIL ค่าไม่ตรง (solver ยังแก้ e-MOSFET ด้วย Shockley ของ VP=0 → disc ผิด/ไม่มีราก)

- [ ] **Step 3: Implement branch e-MOSFET ใน `solve_q_point`**

ถ้า `device.family == FAMILY_EMOSFET` และ `b > 0`: quadratic `u = a − VT`, `qa = K·b²`, `qb = −(2·K·u·b + 1)`, `qc = K·u²` แล้วใช้กรองราก/region check ชุดเดียวกับ Task 4 (`min_vds_saturation` คืน `vgs − VT` ให้เอง)

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 6: Edge cases, error taxonomy และ ER-01 (sensitivity)

**Files:**
- Modify: `fet_analyzer/solver.py` (เฉพาะที่จำเป็น: ข้อความ error และ guard)
- Test: `tests/test_solver_edges.py`

**Interfaces:**
- Consumes: `solve_q_point`, `CircuitInput`, `STATUS_*`, `REGION_*`, `make_circuit`
- Produces: พฤติกรรมคงที่ตามตาราง (ไม่เพิ่ม API ใหม่)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_solver_edges.py`:

```python
import unittest

from fet_analyzer.device import FAMILY_EMOSFET, FAMILY_JFET
from fet_analyzer.solver import STATUS_ERROR, STATUS_WARNING, solve_q_point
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
        r = solve_q_point(make_circuit("EE02", vdd=15, rd=2, rs=1, vt=2, k=1))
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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_solver_edges -v`
Expected: FAIL อย่างน้อยกรณี JFET VGS=+2 (ข้อความยังไม่ตรง) หรือกรณี family mismatch

- [ ] **Step 3: แก้ `solver.py` ให้ผ่าน**

ตรวจว่าข้อความ error ไทยระบุพารามิเตอร์และมีคำว่า "ขอบเขตแบบจำลอง" ในกรณี VGS นอกช่วง; ตรวจว่า `vds < 0` ได้ `STATUS_WARNING` ไม่ใช่ Valid

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 7: สมการอธิบายผล (`report`)

**Files:**
- Create: `fet_analyzer/report.py`
- Test: `tests/test_report.py`

**Interfaces:**
- Consumes: `solver.CircuitInput`, `solver.QPointResult`, `bias.METHOD_*`, `bias.divider_gate_voltage`, `device.FAMILY_EMOSFET`, `units.fmt_v`, `units.fmt_ma`, `units.fmt_ohm`
- Produces:
  - `EquationLine(label: str, text: str)` (frozen dataclass)
  - `equation_lines(case: CircuitInput, result: QPointResult) -> tuple[EquationLine, ...]`
    คืน `()` เมื่อ `result.vgsq_v is None`; มิฉะนั้นคืนอย่างน้อย 3 บรรทัด: สมการอุปกรณ์ (แทนค่า), สมการไบอัส (แทนค่า), Drain Load Line (`VDS = VDD − ID(RD+RS)`) และบรรทัด Region/Cutoff

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_report.py`:

```python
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
        self.assertTrue(any("สมการอุปกรณ์" in l for l in labels))
        self.assertTrue(any("Self-Bias" in l or "ไบอัส" in l for l in labels))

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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_report -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.report'`

- [ ] **Step 3: Implement `fet_analyzer/report.py`**

สร้างข้อความด้วย f-string จากค่าจริงใน `result` (ห้าม hardcode ตัวเลข):
- Shockley: `"ID = IDSS(1 − VGS/VP)² = 8.000 mA × (1 − (-2.000 V)/(-4.000 V))² = 2.000 mA"`
- Square-law: `"ID = K(VGS − VT)² = 1.000 mA/V² × (4.000 V − 2.000 V)² = 4.000 mA"`
- Bias relation ตาม method (divider แสดง `VG` ก่อนแล้ว `VGS = VG − ID·RS`; feedback แสดง `VG = VD = VDD − ID·RD`)
- Load line: `"VDS = VDD − ID(RD + RS) = ..."`
- Region: `"ตรวจ Saturation: VDS = 9.000 V ≥ VGS − VP = 2.000 V → Saturation"` หรือ `"Cutoff: ..."`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_report -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 8: กราฟ SVG (Transfer×Bias และ Drain Load Line)

**Files:**
- Create: `fet_analyzer/charts.py`
- Test: `tests/test_charts.py`

**Interfaces:**
- Consumes: `device.DeviceParams`, `device.transfer_current`, `device.vgs_in_model_range`, `device.threshold_vgs`, `device.FAMILY_EMOSFET`, `solver.QPointResult`, `units.a_to_ma`
- Produces:
  - `ChartLine(label: str, color: str, points: tuple[tuple[float, float], ...])`
  - `Chart(title: str, x_label: str, y_label: str, x_range: tuple[float, float], y_range: tuple[float, float], lines: tuple[ChartLine, ...], q_point: tuple[float, float] | None, q_label: str)`
  - `transfer_chart(dev: DeviceParams, a_v: float, b_ohm: float, result: QPointResult, samples: int = 61) -> Chart` (หน่วยแกน V และ mA)
  - `load_line_chart(vdd_v: float, rd_ohm: float, rs_ohm: float, result: QPointResult) -> Chart`
  - `render_chart_svg(chart: Chart, *, width: int = 560, height: int = 380) -> str`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_charts.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_charts -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.charts'`

- [ ] **Step 3: Implement `fet_analyzer/charts.py`**

- `transfer_chart`: ช่วง x: Shockley device → `min(VP, a, vgsq)·1.1` ถึง `max(0, a, vgsq)` (ถ้า max = 0 ใช้ 0.5); e-MOSFET → `0` ถึง `max(VT, a, vgsq)·1.25` (อย่างน้อย `VT+0.5`) ช่วง y: `0` ถึง `max(ID ของ curve, IDQ)·1.15` (mA, อย่างน้อย 1 mA)
- เส้นอุปกรณ์: sample `samples` จุดในช่วง x ที่ `vgs_in_model_range` (JFET หยุดที่ 0 V) แปลงเป็น mA
- Bias line: ถ้า `b == 0` → `((a, 0), (a, y_max))`; ถ้า `b > 0` → `((a, 0), (a − b·(y_max/1000), y_max))` (หน่วย A→mA)
- `q_point = (result.vgsq_v, result.idq_a·1000)` ถ้ามี, `q_label = f"Q ({vgsq:.2f} V, {idq_ma:.2f} mA)"`
- `load_line_chart`: เส้นจาก `(VDD, 0)` ถึง `(0, VDD/(RD+RS)·1000)` (ถ้า `RD+RS == 0` ใช้ `(0, 0)`); y_max = `max(เส้น, IDQ)·1.15`; Q = `(vdsq, idq_ma)`
- `render_chart_svg`: margin ซ้าย 70, ขวา 20, บน 44, ล่าง 54; แกน + 5 ticks + grid จาง ๆ; `<polyline>` หนึ่งเส้นต่อ `ChartLine`; จุด Q เป็น `<circle r="6">` + เส้น dashed ลงแกน + `<text>` label + legend; ใส่ `<title>` และ `role="img"`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_charts -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 9: Schematic SVG (`schematics`)

**Files:**
- Create: `fet_analyzer/schematics.py`
- Test: `tests/test_schematics.py`

**Interfaces:**
- Consumes: `bias.CASES`, `bias.METHOD_*`, `units.fmt_ohm`, `units.fmt_v`
- Produces:
  - `schematic_svg(family: str, method: str, values: dict[str, float]) -> str`
    (`values` = `vdd, rd, rs, r1, r2, vg` ในหน่วย SI/V; คีย์ที่มีเฉพาะเมื่อใช้)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_schematics.py`:

```python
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
        emos = schematics.schematic_svg(FAMILY_EMOSFET, bias.METHOD_DIVIDER, {"vdd": 15, "rd": 2000, "rs": 500, "r1": 200000, "r2": 100000})
        self.assertNotEqual(jfet, dmos)
        self.assertIn("e-MOSFET", emos)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_schematics -v`
Expected: ERROR `ModuleNotFoundError: No module named 'fet_analyzer.schematics'`

- [ ] **Step 3: Implement `fet_analyzer/schematics.py`**

SVG 560×330 แบบ block diagram: FET กลาง ราง VDD ด้านบน, RD ระหว่าง drain กับราง, RS ระหว่าง source กับ ground (ถ้า `rs > 0`), Gate ต่อตาม method:
fixed → VGG source + ground พร้อม label ค่า; self → RG ลง ground (label RG ไม่มีค่า); divider → R1 ขึ้นราง VDD, R2 ลง ground พร้อมค่าจริง; feedback → RG จาก gate ไป drain node
ตัวต้านทานวาดเป็น zigzag polyline + label ชื่อและค่าจาก `values` (เช่น `"RD = 2 kΩ"`)
สัญลักษณ์ FET ต่างกันจริง: JFET = gate แตะ channel bar; d-MOSFET = gate แยกจาก channel ที่ต่อเนื่อง; e-MOSFET = channel ขาดเป็นท่อน (enhancement) + ข้อความ `"e-MOSFET"` ใน `<text>` ใต้สัญลักษณ์ (JFET/d-MOSFET มี label ของตัวเองทำนองเดียวกัน)

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_schematics -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 10: Web app skeleton — ฟอร์ม, ผลลัพธ์, สมการ, error (`app.py` + template)

**Files:**
- Create: `app.py`, `templates/index.html`, `static/style.css`
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `bias.CASES`, `device.*`, `solver.*`, `report.equation_lines`, `units.*`
- Produces:
  - `app.CASE_DEFAULTS: dict[str, dict[str, float]]` (ค่าตัวอย่าง EE01–EE09 จาก spec)
  - `app.FormError` (exception เก็บข้อความไทย)
  - `app.parse_form(args) -> dict[str, float | str]` (แปลงหน่วย UI → SI ผ่าน units)
  - `app.app` (Flask instance), route `GET /`
  - Template มี `<h1>FET Bias & Q-Point Analyzer</h1>`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

`tests/test_app.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_app -v`
Expected: ERROR `ModuleNotFoundError: No module named 'app'` (หรือ Flask app ยังไม่มี route)

- [ ] **Step 3: Implement `app.py` + template + css**

`app.py`:
- `CASE_DEFAULTS` ตาม spec: EE01 `{vdd:15, vg:-1, rd:2, idss:8, vp:-4}`, EE02 `{vdd:15, rd:2, rs:1, idss:8, vp:-4}`, EE03 `{vdd:15, rd:1, rs:1, r1:400, r2:100, idss:8, vp:-4}`, EE04 `{vdd:15, vg:1, rd:0.5, idss:8, vp:-4}`, EE05 `{vdd:15, rd:1, rs:1, idss:8, vp:-4}`, EE06 `{vdd:15, rd:0.5, rs:0.2, r1:400, r2:100, idss:8, vp:-4}`, EE07 `{vdd:15, vg:4, rd:2, vt:2, k:1}`, EE08 `{vdd:15, rd:2, rs:0.5, r1:200, r2:100, vt:2, k:0.5}`, EE09 `{vdd:12, rd:2, vt:2, k:1}`
- `parse_form`: อ่าน `case` (default `EE02`, ถ้าไม่รู้จักใช้ `EE02`), merge defaults, แปลง float ทีละ field; field ผิด → raise `FormError(f"{label} ต้องเป็นตัวเลข")`; แปลงหน่วยด้วย `units.*`; สร้าง `DeviceParams` ตาม family แล้วคืน dict พร้อม `CircuitInput`
- route `GET /`: เรียก parse → `solve_q_point` → `report.equation_lines` → `render_template("index.html", ...)`; ถ้า `FormError` ให้แสดงข้อความไทยและคงค่า raw ที่ผู้ใช้กรอกไว้ (ไม่แสดงผลลัพธ์)
- template: หัวเรื่อง, ฟอร์ม (select วงจร EE01–EE09 พร้อม optgroup ตามตระกูล, ช่อง input ทุกพารามิเตอร์พร้อมหน่วย, ปุ่ม "คำนวณ"), กล่อง error, ตาราง Q-point (`IDQ, VGSQ, VDSQ, VG, VS, VD`), badge สถานะภาษาไทย, กล่องสมการ
- css: เรียบง่าย โทน navy/teal, การ์ดขอบมน, ตาราง, badge สีตามสถานะ

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_app -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 11: เชื่อมกราฟ + Schematic + preset เข้ากับหน้าเว็บ

**Files:**
- Modify: `app.py`, `templates/index.html`, `static/style.css`
- Test: `tests/test_app.py` (เพิ่ม)

**Interfaces:**
- Consumes: `charts.transfer_chart`, `charts.load_line_chart`, `charts.render_chart_svg`, `schematics.schematic_svg`
- Produces: หน้า `/` แสดง `<svg>` ของกราฟทั้งสองและ schematic เมื่อผลลัพธ์ไม่ใช่ error; ไม่แสดงเมื่อ error

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

เพิ่มใน `tests/test_app.py`:

```python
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
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_app.TestGraphsAndSchematic -v`
Expected: FAIL ไม่มี `<svg>` ของกราฟ / ไม่มี `VGS (V)`

- [ ] **Step 3: Implement**

- ใน route สร้าง `transfer_svg`, `load_svg`, `schematic_svg` เมื่อ `result.status != STATUS_ERROR` (ส่ง `None` เมื่อ error)
- `schematic_svg` รับ `values` จาก `CircuitInput` (แปลงกลับเป็น SI/V ตามที่ฟังก์ชันต้องการ)
- template: section กราฟ 2 คอลัมน์ (ใช้ `|safe` เฉพาะ SVG ที่สร้างจากโค้ดเรา) + schematic + แถวลิงก์ preset ต่อ case (`?case=EE07` ฯลฯ)
- css: grid 2 คอลัมน์สำหรับกราฟ, `svg { max-width: 100%; height: auto; }`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Checkpoint**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

---

### Task 12: เอกสาร README + validation ของเว็บแอป

**Files:**
- Modify: `README.md`, `docs/validation.md`
- Test: ไม่มี test ใหม่ (เอกสาร)

**Interfaces:**
- Consumes: ทุกอย่างที่สร้างเสร็จแล้ว
- Produces: วิธีติดตั้ง/รันเว็บแอป และตาราง validation 9 กรณี

- [ ] **Step 1: อัปเดต `README.md`**

เพิ่มหัวข้อ "Web App (Lab 06)":

```
pip install -r requirements.txt
python app.py
# เปิด http://127.0.0.1:5000
```

พร้อมอธิบาย: รองรับ EE01–EE09, หน่วย UI (V, kΩ, mA, mA/V²), สถานะที่แสดง, โครงสร้างไฟล์ใหม่ และหมายเหตุว่า `src/` เดิมยังใช้ได้

- [ ] **Step 2: อัปเดต `docs/validation.md`**

เพิ่มตารางผลเว็บแอปจาก spec (9 cases): Case, Input, Expected (IDQ/VGSQ/VDSQ/Status) โดยค่า Expected จากตารางคำนวณมือใน spec (ผล Observed ให้กรอกจากหน้าเว็บจริงระหว่างทำ)

- [ ] **Step 3: รัน test ทั้งหมดเป็นครั้งสุดท้าย**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทั้งหมด

- [ ] **Step 4: ทดลองรันแอปจริง (smoke test)**

Run: `python app.py` (background) แล้ว `python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5000/').status)"`
Expected: `200`; แล้วปิด server

- [ ] **Step 5: Checkpoint**

สรุปไฟล์ที่เปลี่ยนทั้งหมดให้เจ้าของ repo (ยังไม่ commit)

---

## Self-Review Notes (ผู้เขียนแผนตรวจเองแล้ว)

- **Spec coverage:** ER-01 (Task 6 + 11), ER-02 (Task 4/6), ER-03 (Task 7 + 10), ER-04 (Task 8 + 11), ER-05 (Task 10/11), ER-06 (Task 7 + 12), 9 cases (Task 3 + 4/5), graphs (Task 8), schematic (Task 9), units (Task 1)
- **Type consistency:** `QPointResult` field names (`vg_v/vs_v/vd_v`) ตรงกับที่ใช้ใน report/charts/app; `ChartLine/Chart` ตรงกันระหว่าง Task 8 กับ 11
- **Review Focus:** ทุกข้อมี test ระบุในตาราง (ข้อ 1 → EE07/EE08/cutoff, 2 → device + EE01 VG=+2, 3 → EE04, 4 → EE03, 5 → EE02 VDD=6/2, 6 → units + ตารางอ้างอิง)
