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

