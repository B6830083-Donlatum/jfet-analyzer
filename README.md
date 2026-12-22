# JFET Analyzer

โปรแกรม Python สำหรับวิเคราะห์ N-channel JFET (DC):
- **Transfer Characteristic** ตามสมการ Shockley
- **Self-Bias Q-point** พร้อมตรวจ Operating Region และ Warning

## Requirements

- Python 3
- matplotlib (`python -m pip install matplotlib`)

## Units

ใช้ระบบ SI ตลอดทั้งโปรแกรม: กระแส **(A)** แรงดัน **(V)** ความต้านทาน **(Ω)**

> ระวัง: IDSS = 8 mA ต้องป้อนเป็น `0.008` A, RS = 1 kΩ ต้องป้อนเป็น `1000` Ω

## วิธีรัน

Transfer characteristic (ID vs VGS) + บันทึกกราฟ:
```
python src\jfet_model.py
```

Self-Bias Q-point:
```
python src\self_bias.py
```

ตัวอย่างผลลัพธ์ (VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V):
```
[J4: VDD=15.0 V, RD=2000.0 ohm, RS=1000.0 ohm] status = Valid  (Saturation)
  IDQ  = 0.002000 A
  VGSQ = -2.0000 V
  VDSQ = 9.0000 V
```

## โครงสร้าง

```
jfet-analyzer/
├── README.md
├── src/
│   ├── jfet_model.py   # transfer current and curve samples
│   └── self_bias.py    # Q-point and operating-region checks
├── docs/
│   ├── ideas.md        # own brainstorm + AI review
│   ├── design.md       # requirements, acceptance, data flow
│   └── validation.md   # manual reference comparison
└── outputs/
    └── transfer_curve.png
```

## Web App (Lab 06) · FET Bias & Q-Point Analyzer

เว็บแอป Flask ภาษาไทยสำหรับวิเคราะห์ DC Bias ของ N-channel FET 3 ตระกูล
(JFET, d-MOSFET, e-MOSFET) ผ่าน 9 วงจร EE01–EE09 (Fixed / Self / Voltage Divider /
Drain Feedback) แสดง Q-point (`IDQ, VGSQ, VDSQ`), Node Voltages (`VG, VS, VD`),
Operating Status, กราฟ Transfer × Bias Line, Drain Load Line, Schematic และสมการที่ใช้
แผงผลลัพธ์แสดงเพิ่ม: `VDS(min)` สำหรับ Saturation, กำลังสูญเสีย `PD = VDSQ × IDQ` (mW),
พารามิเตอร์อุปกรณ์ที่ใช้จริง (`VP`/`IDSS` หรือ `VT`/`K`) และ Region ภาษาไทย

### ติดตั้งและรัน

```
python -m pip install -r requirements.txt
python app.py
```

เปิด http://127.0.0.1:5000

### หน่วยในหน้าเว็บ

| ปริมาณ | หน่วย |
|---|---|
| แรงดัน (VDD, VG, VP, VT, VGS, VDS) | V |
| ความต้านทาน (RD, RS, RG, R1, R2) | kΩ |
| กระแส (IDSS, IDQ) | mA |
| ค่าคงที่ K ของ e-MOSFET | mA/V² |

### รัน test

```
python -m unittest discover -s tests -v
```

### โครงสร้าง (Lab 06)

```
app.py                  # Flask route หน้าเดียว GET /
fet_analyzer/
  device.py             # Shockley (JFET/d-MOSFET) และ Square-law (e-MOSFET)
  bias.py               # Bias Line VGS = A − B·ID + registry EE01–EE09
  solver.py             # หา Q-point, กรองราก, ตรวจ Operating Region
  report.py             # สมการแทนค่าคำอธิบายผล
  charts.py             # กราฟ SVG (Transfer × Bias, Drain Load Line)
  schematics.py         # วงจร SVG ตามชนิด FET และวิธีไบอัส
  units.py              # แปลงหน่วย UI ↔ SI
templates/index.html
static/style.css
tests/
```

> `src/` เดิมของ Lab 5 ยังใช้ได้ตามปกติ (CLI) และไม่ได้ถูกแก้ไข

## ข้อจำกัดของแบบจำลอง

- ใช้ได้เฉพาะ N-channel JFET ในย่าน Saturation (`VDS ≥ VGS − VP`) ช่วง `VP ≤ VGS ≤ 0`
- `VGS ≤ VP` → Cutoff (ID = 0, ผลปกติ) · `VGS > 0` หรือ `VP ≥ 0` → Error
- ไม่ผ่านเงื่อนไข Saturation → แสดง Warning ไม่ใช่ Q-point ที่เชื่อถือได้
- เป็นแบบจำลอง DC อุดมคติ ไม่คิดผลของอุณหภูมิ
