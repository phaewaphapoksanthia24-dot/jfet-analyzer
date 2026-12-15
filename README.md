# JFET Bias Checker

ENG29 2121 · Lab 05 · Individual JFET Project

โปรแกรม Python CLI สำหรับวิเคราะห์ **N-channel JFET** ตามแบบจำลอง Shockley:
สร้าง transfer characteristic, หา Q-point ของวงจร **self-bias** และตรวจว่า
จุดทำงานนั้นอยู่ในบริเวณ **saturation** จริงหรือไม่ พร้อมกราฟที่มีหน่วยครบ

## ขอบเขต

- N-channel JFET หนึ่งชนิด, DC transfer characteristic, DC self-bias
- หน่วยที่ใช้ทั้งระบบ: กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V**
- ไม่รวม: MOSFET, P-channel, AC analysis, SPICE, Web UI

## ติดตั้ง

```powershell
python -m pip install -r requirements.txt
```

## ใช้งาน

### Transfer characteristic

```powershell
python -m src.cli transfer --idss 8 --vp -4 --steps 41 --out outputs/transfer_curve.png
```

### Self-bias Q-point

```powershell
python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
```

ตัวอย่างผลรันจริง:

```
Self-bias Q point (N-channel JFET)
  Inputs : IDSS = 8 mA, VP = -4 V, VDD = 15 V, RD = 2 kOhm, RS = 1 kOhm
  IDQ    : 2.000 mA
  VGSQ   : -2.000 V  (= -IDQ * RS)
  VDSQ   : 9.000 V  (= VDD - IDQ * (RD + RS))
  VGS-VP : 2.000 V  (minimum VDS for saturation)
  Region : SATURATION
  Status : OK - Q point is inside the Shockley saturation region
```

ถ้า `VDD` ต่ำเกินไป โปรแกรมจะไม่รายงานว่าเป็น Q-point ที่ใช้ได้:

```powershell
python -m src.cli qpoint --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1
```

```
  VDSQ   : 0.000 V  (= VDD - IDQ * (RD + RS))
  Region : TRIODE
  WARNING: VDS = 0.000 V < VGS - VP = 2.000 V; Shockley saturation model is not applicable.
  Status : WARNING - these values are not a usable Q point
```

| Exit code | ความหมาย |
|---|---|
| `0` | สำเร็จ (Q-point อยู่ใน saturation) |
| `2` | input ผิดขอบเขต (เช่น `VP` ติดบวก, `RS = 0`) |
| `3` | คำนวณได้แต่โมเดลใช้ไม่ได้ (ต้องอ่าน WARNING) |

## ทดสอบ

```powershell
python -m unittest discover -v
python -m src.verify_cases
```

## เอกสาร

- [`docs/ideas.md`](docs/ideas.md) — แนวคิดก่อนใช้ AI และผลการ review
- [`docs/design.md`](docs/design.md) — requirements, acceptance criteria, I/O contract, data flow
- [`docs/validation.md`](docs/validation.md) — ผลตรวจสอบกับสมการด้วยมือ (J1–J6)

## โครงสร้าง

```
jfet-analyzer/
├── src/
│   ├── errors.py        # InputError
│   ├── jfet_model.py    # Shockley transfer + curve + plot
│   ├── self_bias.py     # Q-point (bisection) + operating region
│   ├── cli.py           # command line interface
│   └── verify_cases.py  # รันเคส J1–J6 แล้วรายงาน PASS/FAIL
├── tests/               # unittest
├── docs/
└── outputs/
```
