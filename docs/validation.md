# Validation: JFET Analyzer

ระบบหน่วย: SI (A, V, Ω) · ผล Observed ต้องมาจากการรันจริงของคุณเอง

คำสั่งรัน:
```
python src\jfet_model.py
python src\self_bias.py
```

## ตารางกรณีทดสอบ

| Case | Input / เงื่อนไข | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| J1 | IDSS=0.008 A, VP=−4 V, VGS=0 V | ID = 0.008 A (=IDSS) | ID = 0.008000 A | PASS |
| J2 | ค่าเดิม, VGS=VP=−4 V | ID = 0 A (Cutoff) | ID = 0.000000 A | PASS |
| J3 | ค่าเดิม, VGS=−2 V | ID = 0.002 A | ID = 0.002000 A | PASS |
| J4 | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=0.008 A, VP=−4 V | IDQ=0.002 A, VGSQ=−2 V, VDSQ=9 V, สถานะ Valid | IDQ=0.002000 A, VGSQ=−2.0000 V, VDSQ=9.0000 V, Valid (Saturation) | PASS |
| J5 | เหมือน J4 เปลี่ยน VDD=6 V | IDQ=0.002 A, VDSQ=0 V, สถานะ Warning | IDQ=0.002000 A, VDSQ=0.0000 V, Warning (Ohmic/Unclear) | PASS |
| J6 | VP=+2 V หรือ VGS=1 V | Error (ValueError) | ValueError: VP must be < 0 ... / VGS > 0 is outside the Shockley model ... | PASS |

## การคำนวณอ้างอิงด้วยมือ

### Transfer (J3): VGS = −2 V

ID = IDSS(1 − VGS/VP)² = 0.008(1 − (−2)/(−4))² = 0.008(1 − 0.5)² = 0.008 × 0.25 = **0.002 A**

### Self-Bias (J4): VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=0.008 A, VP=−4 V

จาก VGS = −ID·RS (RS = 1000 Ω) แทนใน Shockley:

ID = 0.008(1 − (−ID×1000)/(−4))² = 0.008(1 − 250·ID)²

แก้สมการได้ 500·ID² − 5·ID + 0.008 = 0 → ID = (5 ± √(25 − 16)) / 1000 = (5 ± 3) / 1000

ได้ **ID = 0.002 A หรือ 0.008 A**

### เหตุผลการเลือกราก (J4)

- ID = 0.008 A → VGS = −0.008 × 1000 = −8 V ซึ่ง < VP = −4 V → อยู่นอกช่วง `VP ≤ VGS ≤ 0` → **ตัดทิ้ง**
- ID = 0.002 A → VGS = −2 V ซึ่งอยู่ในช่วง → **เลือก** → VDS = 15 − 0.002(2000+1000) = **9 V** และ 9 ≥ −2−(−4) = 2 → Valid

## สรุปผล

รันครบ 6 cases: PASS 6 / FAIL 0

- Transfer (J1–J3): ผลตรงกับสมการ Shockley และ Cutoff ที่ VGS ≤ VP ให้ ID = 0 ตามที่ออกแบบ
- Self-Bias (J4–J5): J4 ได้ Q-point ใน Saturation (Valid) ส่วน VDD ต่ำ (J5) ได้ Warning เพราะ VDS ไม่ผ่านเงื่อนไข
- Error handling (J6): ค่าที่ผิดเงื่อนไข (`VP ≥ 0`, `VGS > 0`) ถูกปฏิเสธด้วย ValueError ไม่แสดงผลลัพธ์หลอก

หมายเหตุ: ค่า Observed มาจากการรันโค้ดจริงในเครื่อง (ควรรันซ้ำด้วยตัวเองเพื่อยืนยัน)

## Web App (Lab 06) · Reference Cases

รัน `python app.py` เปิด http://127.0.0.1:5000 (หน่วย UI: V, kΩ, mA, mA/V²)
Observed ดึงจากหน้าเว็บจริงด้วยสคริปต์ smoke test (server พอร์ต 5057) เมื่อ 2026-12-22

| Case | Input | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| EE01 | VDD=15, VG=−1, RD=2, IDSS=8, VP=−4 | IDQ=4.5 mA, VGSQ=−1 V, VDSQ=6 V, Valid | IDQ=4.500 mA, VGSQ=−1.000 V, VDSQ=6.000 V, Saturation | PASS |
| EE02 | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | IDQ=2 mA, VGSQ=−2 V, VDSQ=9 V, Valid | IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=9.000 V, Saturation | PASS |
| EE03 | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=−4 | IDQ≈4.127 mA, VGSQ≈−1.127 V, VDSQ≈6.746 V, Valid | IDQ=4.127 mA, VGSQ=−1.127 V, VDSQ=6.746 V, Saturation | PASS |
| EE04 | VDD=15, VG=+1, RD=0.5, IDSS=8, VP=−4 | IDQ=12.5 mA, VGSQ=1 V, VDSQ=8.75 V, Valid | IDQ=12.500 mA, VGSQ=1.000 V, VDSQ=8.750 V, Saturation | PASS |
| EE05 | VDD=15, RD=1, RS=1, IDSS=8, VP=−4 | IDQ=2 mA, VGSQ=−2 V, VDSQ=11 V, Valid | IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=11.000 V, Saturation | PASS |
| EE06 | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=−4 | IDQ≈11.266 mA, VGSQ≈0.747 V, VDSQ≈7.114 V, Valid | IDQ=11.266 mA, VGSQ=0.747 V, VDSQ=7.114 V, Saturation | PASS |
| EE07 | VDD=15, VG=+4, RD=2, VT=2, K=1 | IDQ=4 mA, VGSQ=4 V, VDSQ=7 V, Valid | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=7.000 V, Saturation | PASS |
| EE08 | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | IDQ=2 mA, VGSQ=4 V, VDSQ=10 V, Valid | IDQ=2.000 mA, VGSQ=4.000 V, VDSQ=10.000 V, Saturation | PASS |
| EE09 | VDD=12, RD=2, VT=2, K=1 (Gate→Drain ผ่าน RG) | IDQ=4 mA, VGSQ=4 V, VDSQ=4 V, Valid | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=4.000 V, Saturation | PASS |
| Edge | EE07, VG=1 (< VT) | Cutoff, IDQ=0 | Cutoff: IDQ=0.000 mA, VGSQ=1.000 V, VDSQ=15.000 V | PASS |
| Edge | EE02, VDD=6 | Warning (ไม่ผ่าน Saturation) | คำเตือน: VDSQ=0.000 V < VGS−VP=2 V (Ohmic) | PASS |
| Edge | EE02, VP=+2 | Error ระบุ VP | ผิดพลาด: "VP (VGS(off)) ต้องเป็นค่าติดลบ..." | PASS |
| Edge | EE02, IDSS=−8 | Error ระบุ IDSS | ผิดพลาด: "IDSS ต้องมากกว่า 0" | PASS |

สรุป: 13/13 PASS · และ `python -m unittest discover -s tests -v` ผ่านทั้ง suite (91 tests)

อัปเดต 2026-12-22 (increment 2): หน้าเว็บแสดงเพิ่ม `VDS(min)`, `PD` (mW), พารามิเตอร์อุปกรณ์,
Region ภาษาไทย และช่อง `RG` สำหรับ Self-Bias/Feedback (RG ไม่มีผลต่อ Q ในแบบจำลองอุดมคติ)
กราฟมี minor grid + จุดตัดแกนกำกับ และ Schematic ใช้สัญลักษณ์มาตรฐานพร้อมขา G/D/S
— `python -m unittest discover -s tests -v` ผ่านทั้ง suite (112 tests)


