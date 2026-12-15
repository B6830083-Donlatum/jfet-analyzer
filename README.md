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

## ข้อจำกัดของแบบจำลอง

- ใช้ได้เฉพาะ N-channel JFET ในย่าน Saturation (`VDS ≥ VGS − VP`) ช่วง `VP ≤ VGS ≤ 0`
- `VGS ≤ VP` → Cutoff (ID = 0, ผลปกติ) · `VGS > 0` หรือ `VP ≥ 0` → Error
- ไม่ผ่านเงื่อนไข Saturation → แสดง Warning ไม่ใช่ Q-point ที่เชื่อถือได้
- เป็นแบบจำลอง DC อุดมคติ ไม่คิดผลของอุณหภูมิ
