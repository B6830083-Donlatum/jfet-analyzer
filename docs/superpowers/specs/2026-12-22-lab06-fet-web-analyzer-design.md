# Design: Lab 06 — FET Bias & Q-Point Analyzer (Web)

- **วันที่:** 2026-12-22
- **โปรเจกต์:** jfet-analyzer (ต่อยอดจาก Lab 5)
- **ใบงาน:** ENG29 2121 Lab 06 · Engineering Requirements · Student-designed Web UI
- **สถานะ:** รออนุมัติจากเจ้าของโปรเจกต์

## บริบทและเหตุผล (Intent & why)

Lab 5 ของเราเป็น CLI Python เล็ก ๆ สำหรับ N-channel JFET เท่านั้น
(`src/jfet_model.py` = เส้นโค้ง Shockley + กราฟ matplotlib, `src/self_bias.py` = แก้สมการ Self-Bias
หา Q-point พร้อมตรวจ Saturation) ใบงาน Lab 06 ต้องการให้ต่อยอดเป็น **เว็บแอปวิเคราะห์
DC Bias ของ FET ครบ 3 ตระกูล** (JFET, d-MOSFET, e-MOSFET) ผ่าน 9 วงจร EE01–EE09 เพื่อใช้
เป็นเครื่องมือเรียนการสอน Electronics ได้จริง: เห็นจุดตัดสมการอุปกรณ์กับสมการไบอัส
เห็น Drain Load Line และเห็นว่า Q ขยับอย่างไรเมื่อเปลี่ยนพารามิเตอร์

สาเหตุที่ทำแบบเว็บ: ใบงานกำหนด Web UI และผู้ใช้คือเพื่อนนักศึกษา EE ที่ต้องเลือกวงจร ปรับค่า
และอธิบายผลได้จากหน้าเดียว โดยไม่ต้องแก้โค้ดหรือรัน command line

## Goals

- G1: รองรับครบทั้ง 9 กรณี EE01–EE09 (3 ตระกูล FET × 4 วิธีไบอัสตามความเหมาะสม)
- G2: คำนวณ Q-point `IDQ, VGSQ, VDSQ` และ Node Voltages `VG, VS, VD` จาก Input ปัจจุบันจริงเสมอ
- G3: ตรวจ Operating Region (Saturation / Ohmic / Cutoff) และไม่ประกาศผลว่า Valid เมื่อแบบจำลองไม่ครอบคลุม
- G4: แสดงกราฟ Transfer Characteristic × Bias Line พร้อมจุดตัด Q
- G5: แสดง DC Drain Load Line บนแกน VDS–ID พร้อม Q
- G6: เปลี่ยนพารามิเตอร์แล้ว Q และกราฟเปลี่ยนตามทันทีในรอบคำนวณถัดไป (ไม่แคชผลเก่า)
- G7: แสดง Schematic ที่ตรงกับชนิด FET และวงจรไบอัสที่เลือก
- G8: แสดงสมการที่ใช้จริงพร้อมแทนค่าตัวเลข เพื่อให้ผู้เรียนอธิบายผลได้
- G9: Web UI ภาษาไทย หน่วยครบทุกค่า (V, kΩ, mA, mA/V²)
- G10: มี test อัตโนมัติ (unittest) ครอบคลุมสมการ, 9 กรณีอ้างอิง, edge case และหน้าเว็บ

## Non-goals

- P-channel FET, AC analysis, Bode plot, transient, temperature effects
- SPICE / multi-transistor circuits / การเชื่อมต่ออุปกรณ์วัดจริง
- ระบบ login, database, การเก็บประวัติการคำนวณ
- ไม่แก้หรือลบ `src/jfet_model.py`, `src/self_bias.py` และ `outputs/` เดิมของ Lab 5
- ไม่ตอบคำถามสรุปการเรียนรู้ 5 ข้อแทนนักศึกษา (เป็นงานเขียนคำตอบของเจ้าของ repo)

## Anti-goals (ทำแล้วถือว่าล้มเหลว)

- Hardcode ตัวเลขผลลัพธ์ใน template หรือ JS
- ประกาศ `Valid` / `MODEL_VALID` โดยไม่ตรวจ Region
- แสดงค่าเก่าค้างเมื่อ Input เปลี่ยน (ผิด ER-01)
- กราฟวาดจากค่าคนละชุดกับตารางผลลัพธ์ (ผิด ER-04)
- ใช้ Shockley กับ e-MOSFET หรือใช้สมการไบอัสผิดชนิดวงจร

## Constraints

- N-channel DC เท่านั้น ตามใบงาน
- ต่อยอดจาก repo Lab 5 (โครงสร้าง Python 3, หน่วย SI ภายใน)
- Web app ต้องรัน offline ได้บนเครื่องนักศึกษา (Windows) ไม่พึ่ง CDN
- หน่วย UI ตามใบงาน: V, kΩ, mA และ K เป็น mA/V²
- `VP = VGS(off) < 0` สำหรับ JFET/d-MOSFET

## Approaches considered

| # | แนวทาง | ข้อดี | ข้อเสีย | ผล |
|---|---|---|---|---|
| A | Flask + server-side SVG | ต่อยอด Python เดิมได้ตรง, เทสต์สมการด้วย unittest ได้, ไม่พึ่ง JS/CDN, offline | UI ไม่โต้ตอบทันที (ต้องกดคำนวณใหม่) | **เลือก** |
| B | Static HTML + JS ล้วน | UI ลื่น, slider/กราฟสด | ต้องย้ายสมการไป JS, ทิ้งโค้ด Lab 5, เทสต์ยาก | ตัด |
| C | Flask API + JS front end (Chart.js) | โต้ตอบดีสุด | ชิ้นส่วนเยอะ, ต้อง vendor lib ถ้าอยาก offline | ตัด |

เหตุผลที่เลือก A: ใบงานให้อิสระด้าน UI แต่ให้คะแนนที่ความถูกต้องของสมการ Q-point, กราฟ และ
การอธิบายผล (rubric 10 คะแนน) การคำนวณฝั่ง Python ทำให้ตรวจสอบความถูกต้องด้วย test ได้ตรง
จุดที่สุด และได้ต่อยอดจาก Lab 5 ตามเจตนาของใบงาน ส่วนเรื่องโต้ตอบ ใบงานระบุชัดว่า
"ไม่จำกัดว่าจะใช้การกดคำนวณใหม่หรือการปรับค่าแบบโต้ตอบ"

## Decisions made with the owner

- เลือกแนวทาง A (Flask + server-side SVG)
- ทำงานใน repo `jfet-analyzer` นี้
- UI ภาษาไทย ครอบคลุมครบ 9 กรณี และมี test

## Design

### ภาพรวมสถาปัตยกรรม

```
Browser (form GET /?device=...&bias=...&vdd=...)
   │
   ▼
app.py (Flask) ── parse_form / units.py  (kΩ→Ω, mA→A, mA/V²→A/V²)
   │
   ├── device.py    : Shockley / Square-law + cutoff + region limits
   ├── bias.py      : bias line VGS = A − B·ID + circuit metadata EE01–EE09
   ├── solver.py    : แก้สมการ → กรองราก → Q-point → Node Voltages → Status
   ├── charts.py    : SVG transfer×bias และ drain load line
   └── schematics.py: SVG วงจรตาม device × bias
   │
   ▼
templates/index.html + static/style.css  (HTML + inline SVG)
```

ทุก request คำนวณใหม่จาก query string ทั้งหมด ไม่มี state หรือ caching
(ตอบ ER-01 โดยโครงสร้าง)

### ไฟล์และโครงสร้าง

```
jfet-analyzer/
├── app.py                          # Flask routes (GET /) + parse form
├── requirements.txt                # Flask
├── fet_analyzer/
│   ├── __init__.py
│   ├── units.py                    # แปลงหน่วย UI → SI และ error ภาษาไทย
│   ├── device.py                   # แบบจำลอง FET 3 ตระกูล
│   ├── bias.py                     # bias relation + ข้อมูล EE01–EE09
│   ├── solver.py                   # Q-point solver + status
│   ├── charts.py                   # SVG graphs
│   └── schematics.py               # SVG circuit diagrams
├── templates/
│   └── index.html                  # ฟอร์ม + ผลลัพธ์ + กราฟ (Jinja)
├── static/
│   └── style.css
├── tests/
│   ├── test_device.py
│   ├── test_units.py
│   ├── test_solver_cases.py        # EE01–EE09 reference values
│   ├── test_solver_edges.py        # cutoff / warning / error
│   ├── test_charts.py
│   └── test_app.py                # Flask test client
├── docs/ ...                       # เอกสารเดิม + specs/plans ใหม่
├── src/ ...                        # โค้ด Lab 5 เดิม คงไว้ไม่แตะ
└── outputs/ ...                    # ผลเดิม คงไว้
```

### แบบจำลองอุปกรณ์ (`device.py`)

| ครอบครัว | สมการนำกระแส | ช่วงที่แบบจำลองใช้ | Saturation ต้อง |
|---|---|---|---|
| JFET | `ID = IDSS(1 − VGS/VP)²` | `VP ≤ VGS ≤ 0` (gate ต้องไม่ forward) | `VDS ≥ VGS − VP` |
| d-MOSFET | `ID = IDSS(1 − VGS/VP)²` | `VGS ≥ VP` (VGS บวกได้) | `VDS ≥ VGS − VP` |
| e-MOSFET | `ID = K(VGS − VT)²` | `VGS > VT` (มิฉะนั้น Cutoff) | `VDS ≥ VGS − VT` |

- `VP < 0`, `IDSS > 0`, `K > 0`, `VT > 0` ถูก validate ก่อนคำนวณ
- `VGS ≤ VP` (JFET/d-MOS) หรือ `VGS ≤ VT` (e-MOS) = Cutoff, `ID = 0` เป็นสภาวะปกติ
- ฟังก์ชัน pure function: `transfer_current(family, params, vgs)`,
  `cutoff_vgs(family, params)`, `min_vds_saturation(family, params, vgs)`

### ความสัมพันธ์ไบอัส (`bias.py`)

ทุกวงจรเขียนเป็น **Bias Line** เดียวรูป `VGS = A − B·ID`

| Bias | A | B | Node Voltages |
|---|---|---|---|
| Fixed | `VG` (= VGG) | `RS` (ปกติ 0) | `VS = ID·RS`, `VD = VDD − ID·RD`, `VG = VGG` |
| Self | `0` | `RS` | `VS = ID·RS`, `VD = VDD − ID·RD`, `VG = 0` |
| Voltage Divider | `VDD·R2/(R1+R2)` | `RS` | `VG = VDD·R2/(R1+R2)`, `VS = ID·RS`, `VD = VDD − ID·RD` |
| Drain Feedback | `VDD` | `RD + RS` | `VG = VD = VDD − ID·RD`, `VS = ID·RS` |

หมายเหตุ: `RG` ไม่มีผลต่อ DC ในแบบจำลองอุดมคติ (`IG ≈ 0`) จึงแสดงเป็นคำอธิบายใน UI
มากกว่าจะเป็น input ที่มีผลต่อ Q

Circuit metadata กำหนดกรณี EE01–EE09 ไว้ที่เดียว:

| Case | Family | Bias | พารามิเตอร์ที่ใช้ |
|---|---|---|---|
| EE01 | JFET | Fixed | VDD, VGG, RD, IDSS, VP |
| EE02 | JFET | Self | VDD, RD, RS, IDSS, VP |
| EE03 | JFET | Divider | VDD, RD, RS, R1, R2, IDSS, VP |
| EE04 | d-MOSFET | Fixed | VDD, VGG, RD, IDSS, VP |
| EE05 | d-MOSFET | Self | VDD, RD, RS, IDSS, VP |
| EE06 | d-MOSFET | Divider | VDD, RD, RS, R1, R2, IDSS, VP |
| EE07 | e-MOSFET | Fixed | VDD, VGG, RD, VT, K |
| EE08 | e-MOSFET | Divider | VDD, RD, RS, R1, R2, VT, K |
| EE09 | e-MOSFET | Feedback | VDD, RD, VT, K |

### Solver (`solver.py`)

ขั้นตอน (pure function `solve_q_point(...)` คืน dataclass):

1. **Validate** พารามิเตอร์ (ค่า > 0 ตามข้อจำกัด, RD/RS ≥ 0, R1+R2 > 0)
2. **Cutoff check**: ที่ `ID = 0` ได้ `VGS = A`
   - ถ้า JFET/d-MOS: `A ≤ VP` หรือ e-MOS: `A ≤ VT` → `status = cutoff`, `IDQ = 0`,
     คำนวณ node voltages และ `VDSQ = VDD`
3. **แก้สมการ**: แทน `VGS = A − B·ID` ในสมการอุปกรณ์
   - Shockley: `IDSS·w²·ID² + (2·IDSS·u·w − 1)·ID + IDSS·u² = 0`
     โดย `u = 1 − A/VP`, `w = B/VP`
   - Square-law: `K·B²·ID² − (2·K·u·B + 1)·ID + K·u² = 0` โดย `u = A − VT`
   - กรณี `B = 0` (Fixed Bias, RS = 0): ไม่ต้องแก้ quadratic ใช้ `ID = transfer(VGS = A)` ตรง ๆ
4. **กรองรากทางฟิสิกส์**: `ID ≥ 0` และ VGS อยู่ในช่วงของแบบจำลอง
   (`VP ≤ VGS ≤ 0` สำหรับ JFET, `VGS ≥ VP` สำหรับ d-MOSFET, `VGS > VT` สำหรับ e-MOSFET)
5. ถ้าไม่มีรากผ่าน → `status = error` "ไม่มีจุดทำงานที่สมเหตุสมผลในขอบเขตแบบจำลอง"
6. ถ้ามีหลายราก → เลือกรากที่ `ID` น้อยสุด (จุดตัดแรกจาก VGS = 0 ซึ่งเป็นจุดเสถียรตาม
   ธรรมเนียมเดียวกับ Lab 5) และบันทึกรากทั้งหมดไว้ในผลลัพธ์เพื่อแสดงในสมการ
7. คำนวณ `VG, VS, VD, VDS`
8. **Region check**:
   - `VDS < 0` → `warning` (วงจรเป็นไปไม่ได้ทางกายภาพ)
   - `VDS < VGS − VP` (หรือ `− VT`) → `warning` "ไม่อยู่ใน Saturation (Ohmic) แบบจำลองไม่ยืนยัน Q-point นี้"
   - ผ่านทั้งหมด → `valid` (Saturation)
9. คืน dataclass: `status`, `region`, `idq_a`, `vgsq_v`, `vdsq_v`, `vg_v`, `vs_v`, `vd_v`,
   `message_th`, `roots_a`, `equations` (รายการสมการพร้อมค่าที่แทนแล้ว)

### หน่วย (`units.py`)

- UI: แรงดัน V, ความต้านทาน kΩ, กระแส mA, K เป็น mA/V²
- ภายใน: SI (V, Ω, A, A/V²) แปลงที่จุดเดียว `parse_form()` ตามแบบเดียวกับโปรเจกต์อื่นของเจ้าของ repo
- ข้อความ error ภาษาไทยระบุชื่อพารามิเตอร์ เช่น
  `"IDSS ต้องมากกว่า 0 mA"`, `"VP ต้องเป็นค่าติดลบ (V) สำหรับ N-channel JFET"`

### Web UI (`templates/index.html`)

หน้าเดียว `GET /`:

1. **หัวเรื่อง** ชื่อระบบ + วิชา + คำอธิบายสั้น
2. **ฟอร์มเลือกวงจร** (method GET): device select, bias select, preset ลิงก์ค่าตัวอย่างจากใบงาน
   (EE02, EE03, EE04, EE06, EE07, EE08, EE09), ช่อง input ที่เกี่ยวข้องพร้อมหน่วย,
   ปุ่ม "คำนวณ"
3. **แผงผลลัพธ์**:
   - Status badge (Valid / Cutoff / Warning / Error) + คำอธิบายภาษาไทย
   - ตาราง Q-point: `IDQ (mA)`, `VGSQ (V)`, `VDSQ (V)`, `VG`, `VS`, `VD` พร้อมหน่วย
   - กล่องสมการ: Shockley หรือ Square-law (แทนค่า), Bias relation, Load line, Region check
   - หมายเหตุ RG (ไม่มีผลต่อ DC)
4. **กราฟ SVG 2 รูป**: Transfer × Bias line และ Drain Load Line
5. **Schematic SVG** ของวงจรที่เลือก

ถ้า Input ผิด: แสดง error ภาษาไทยแทนผลลัพธ์ ไม่ crash, ฟอร์มคงค่าที่กรอกไว้

### กราฟ (`charts.py`)

- **Transfer chart**: แกน x = VGS (V), แกน y = ID (mA)
  - ช่วงแกนเลือกตามครอบครัว: JFET/d-MOS `[VP, max(0, VGSQ)]`, e-MOS `[0, max(VT, VGSQ)·1.2]`
  - วาดเส้นอุปกรณ์ทีละ sample (≥ 60 จุด), Bias line (เส้นตั้งถ้า `B = 0`), จุด Q
    พร้อมเส้น dashed ลงแกนและ label `(VGSQ, IDQ)`, legend
- **Load line**: แกน x = VDS (V), แกน y = ID (mA)
  - เส้นโหลดจาก `(VDD, 0)` ถึง `(0, VDD/(RD+RS))` (ถ้า `RD+RS = 0` ไม่ต้องวาด)
  - จุด Q ที่ `(VDSQ, IDQ)` พร้อม dashed guide และ label
- กราฟทั้งคู่รับค่าจากผลลัพธ์เดียวกัน (ตอบ ER-04)

### Schematic (`schematics.py`)

SVG แบบ block diagram: สัญลักษณ์ FET ต่างตามครอบครัว (JFET = gate เป็นเส้นต่อกับ channel,
d-MOS = gate แยกด้วย oxide + channel มี depletion, e-MOS = channel ขาด), ต่อกับ VDD, RD,
RS, R1/R2 หรือ RG ตาม topology, แสดงชื่อ element พร้อมค่าที่ใช้จริง

### สถานะและข้อความ

| Status | เงื่อนไข | ตัวอย่างข้อความไทย |
|---|---|---|
| `valid` | มีรากที่ผ่านทุกเงื่อนไข และ VDS ≥ VGS−VP/VT | "จุดทำงานอยู่ในช่วง Saturation แบบจำลองใช้ได้" |
| `cutoff` | VGS ที่ ID=0 ≤ VP หรือ ≤ VT | "Cutoff: VGS ≤ VGS(off) กระแส Drain = 0" |
| `warning` | มีรากแต่ VDS ไม่ผ่าน Region check หรือ VDS < 0 | "คำเตือน: VDS ต่ำกว่า VGS−VP วงจรอยู่ในช่วง Ohmic" |
| `error` | Input ผิด หรือไม่มีรากทางฟิสิกส์ | "ไม่มีจุดทำงานในขอบเขตแบบจำลอง" |

### Testing strategy (TDD)

เขียน test ก่อน implement ทุกโมดูล (ต้องเห็น fail ก่อน):

1. `test_device.py`: Shockley ที่ VGS=0/VP/กลาง, d-MOS VGS>0, e-MOS cutoff, error ค่าไม่ถูกต้อง
2. `test_units.py`: mA/kΩ/V → SI, error ภาษาไทย
3. `test_solver_cases.py`: ค่าอ้างอิง 9 กรณี (ด้านล่าง) ±0.5 %
4. `test_solver_edges.py`: cutoff (EE07 VG < VT), region warning (EE02 VDD ต่ำ), VP ≥ 0 error,
   JFET VGS > 0 error, ไม่มีราก
5. `test_charts.py`: SVG มีจุด Q ที่ถูกแปลงพิกัด, load line ผ่าน `(VDD, 0)` และ `(0, VDD/(RD+RS))`
6. `test_app.py`: GET / ค่าปกติ → 200 มี IDQ, เปลี่ยน RS แล้วค่าเปลี่ยนตาม (ER-01),
   input ผิด → ข้อความ error ไทย ไม่ crash

### ข้อมูลอ้างอิงตรวจความถูกต้อง (คำนวณมือ)

| Case | Input | Expected (ประมาณ) |
|---|---|---|
| EE02 | VDD=15, RD=2k, RS=1k, IDSS=8m, VP=−4 | IDQ=2 mA, VGSQ=−2 V, VDSQ=9 V, Valid |
| EE03 | EE02 + R1=400k, R2=100k (RD=1k) | IDQ≈4.127 mA, VGSQ≈−1.127 V, VDSQ≈6.746 V, Valid |
| EE04 | VDD=15, RD=0.5k, RS=0, IDSS=8m, VP=−4, VG=+1 | IDQ=12.5 mA, VGSQ=1 V, VDSQ=8.75 V, Valid |
| EE05* | VDD=15, RD=1k, RS=1k, IDSS=8m, VP=−4 | IDQ=2 mA, VGSQ=−2 V, VDSQ=11 V, Valid |
| EE06 | VDD=15, RD=0.5k, RS=0.2k, IDSS=8m, VP=−4, R1=400k, R2=100k | IDQ≈11.266 mA, VGSQ≈0.747 V, VDSQ≈7.114 V, Valid |
| EE07 | VDD=15, RD=2k, RS=0, VT=2, K=1m, VG=+4 | IDQ=4 mA, VGSQ=4 V, VDSQ=7 V, Valid |
| EE08 | VDD=15, RD=2k, RS=0.5k, VT=2, K=0.5m, R1=200k, R2=100k | IDQ=2 mA, VGSQ=4 V, VDSQ=10 V, Valid |
| EE09 | VDD=12, RD=2k, RS=0, VT=2, K=1m, Gate→Drain ผ่าน RG | IDQ=4 mA, VGSQ=4 V, VDSQ=4 V, Valid |
| EE01* | VDD=15, RD=2k, VGG=−1, IDSS=8m, VP=−4 | IDQ=4.5 mA, VGSQ=−1 V, VDSQ=6 V, Valid |

\* EE01/EE05 ใบงานให้เลือกค่าตัวอย่างเอง; ค่าข้างต้นคือ default ที่จะใช้

กรณี Warning/Cutoff สำหรับสาธิต:
- EE02, VDD=6 V → VDSQ=0 V < VGS−VP=2 V → Warning (Ohmic)
- EE07, VG=1 V (< VT) → Cutoff, IDQ=0

## การตอบข้อกำหนด ER ของใบงาน

| ER | ตอบอย่างไร |
|---|---|
| ER-01 | ไม่มี state/cache: ทุกค่าคำนวณจาก query string ปัจจุบัน และ form echo ค่าที่ใช้; test ยืนยันว่าเปลี่ยน RS แล้ว IDQ เปลี่ยน |
| ER-02 | Region check ก่อนประกาศ Valid; แสดง Cutoff/Warning/Error พร้อมเหตุผลและไม่แสดง Q เมื่อไม่มีราก |
| ER-03 | ทุกค่ามีหน่วยชัดเจน, VGS อ้างจาก Gate เทียบ Source, สมการ/กราฟ/ตารางมาจาก `QPointResult` ชุดเดียว |
| ER-04 | กราฟทั้งสองรับ `QPointResult` เดียวกับตาราง ไม่คำนวณซ้ำ |
| ER-05 | UI เลือก FET + Bias, ปรับค่า, เห็น Q, กราฟ, schematic และสมการอธิบายผล |
| ER-06 | หน้าแสดงสมการแทนค่า + region reasoning; คำอธิบายเชิงวิศวกรรมของนักศึกษาเป็นงานเขียนใน README/รายงาน |

## สิ่งที่เหลือให้ผู้สร้างตัดสินใจ (Left to the builder)

- จำนวน sample ของเส้นโค้งและความละเอียด tick ของกราฟ
- โทนสีและ layout (จะใช้สไตล์อ่านง่ายแบบใบงาน: ฟ้าเข้ม/เขียวน้ำทะเล)
- ชื่อ query parameter และค่าตั้งต้นของแต่ละ case
- รูปแบบข้อความสมการภาษาไทย (เช่น ใช้ `V_GS` หรือ V<sub>GS</sub>)
- จะเพิ่ม JS เล็ก ๆ เพื่อซ่อนช่อง input ที่ไม่เกี่ยวข้องหรือไม่ (ไม่บังคับ)
