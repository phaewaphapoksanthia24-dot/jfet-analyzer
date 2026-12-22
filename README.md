# JFET / MOSFET Bias & Q-Point Analyzer

ENG29 2121 · Lab 05 (JFET CLI) + Lab 06 (FET Bias & Q-Point Web App)

โปรเจกต์นี้ต่อยอดจาก Lab 05 เดิม โดยเพิ่ม **เว็บแอป Flask แบบ server-rendered
HTML + inline SVG (ไม่ใช้ JavaScript)** สำหรับวิเคราะห์ FET 3 ครอบครัว
(N-channel JFET, d-MOSFET, e-MOSFET) ครบทั้ง 9 กรณี EE01–EE09 พร้อม Q-point,
node voltages, ขั้นตอนสมการ, กราฟ transfer/bias line, DC drain load line,
schematic และ warnings ตามขอบเขตแบบจำลอง

โหมด CLI เดิมของ Lab 05 ยังทำงานเหมือนเดิมทุกคำสั่ง

## Lab 06 — ขอบเขตและฟีเจอร์

- รองรับ N-channel **JFET**, **d-MOSFET**, **e-MOSFET**
- ครบ 9 กรณี: EE01–EE09
  - JFET: Fixed (EE01), Self (EE02), Voltage-Divider (EE03)
  - d-MOSFET: Fixed (EE04), Self (EE05), Voltage-Divider (EE06)
  - e-MOSFET: Fixed (EE07), Voltage-Divider (EE08), Drain-to-Gate Feedback (EE09)
- แสดง **IDQ (mA), VGSQ (V), VDSQ (V)** และ **VG, VS, VD**
- แสดง device family, bias method, operating status/region และ warnings
- แสดงสมการพร้อมการแทนค่า (device model, bias relation, node voltages, operating region)
- กราฟ SVG แยกกัน 2 แบบ:
  1. **Transfer Characteristic × Bias Line** พร้อมจุด Q
  2. **DC Drain Load Line** (VDS–ID) พร้อมจุด Q
- Schematic SVG ตามชนิดอุปกรณ์และวิธีไบแอส (JFET gate arrow, MOSFET insulated gate,
  d-MOSFET continuous channel, e-MOSFET broken channel)
- ค่า Q-point, เส้นโค้ง, bias line และ schematic คำนวณ/สร้างจาก input จริงทุกครั้ง
  (ไม่ hard-code ผลลัพธ์)
- input ผิดขอบเขต, ไม่ใช่ตัวเลข, ว่าง หรือกรณีไม่รู้จัก → หน้า error HTTP 400 โดยไม่มี
  กราฟ/ค่า Q-point/สถานะผ่าน
- หน่วยที่ใช้: **V**, **kΩ**, **mA**, **mA/V²**
- แบบจำลองเป็น analytical equation model (ไม่ใช่ SPICE)

### ตาราง EE01–EE09 (ค่า default ที่รันจริง)

| Case | Device | Bias | IDQ (mA) | VGSQ (V) | VDSQ (V) | สถานะ |
|---|---|---|---:|---:|---:|---|
| EE01 | N-channel JFET | Fixed | 2.000 | -2.000 | 11.000 | SATURATION |
| EE02 | N-channel JFET | Self | 2.000 | -2.000 | 9.000 | SATURATION |
| EE03 | N-channel JFET | Voltage-Divider | 4.127 | -1.127 | 6.746 | SATURATION |
| EE04 | N-channel d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 | SATURATION |
| EE05 | N-channel d-MOSFET | Self | 2.000 | -2.000 | 9.000 | SATURATION |
| EE06 | N-channel d-MOSFET | Voltage-Divider | 11.266 | 0.747 | 7.114 | SATURATION |
| EE07 | N-channel e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 | SATURATION |
| EE08 | N-channel e-MOSFET | Voltage-Divider | 2.000 | 4.000 | 10.000 | SATURATION |
| EE09 | N-channel e-MOSFET | Drain-to-Gate Feedback | 4.000 | 4.000 | 4.000 | SATURATION |

ดูการคำนวณมือ แนวโน้ม sensitivity, model limits และหลักฐาน browser ใน
[`docs/validation.md`](docs/validation.md)

## ติดตั้ง

ต้องการ **Python 3.10 ขึ้นไป**

```powershell
python -m pip install -r requirements.txt
```

## ใช้งานเว็บแอป (Lab 06)

```powershell
python run_web.py
```

เปิด `http://127.0.0.1:5000` (เปลี่ยน port ได้ด้วย environment variable `PORT`)

Routes:

| Method | Path | คำอธิบาย |
|---|---|---|
| `GET` | `/` | หน้า analyzer (default case EE02) |
| `GET` | `/?case=EE01`…`EE09` | โหลด case ที่ระบุพร้อมค่า default |
| `POST` | `/analyze` | รับ `case` + input fields แล้ววิเคราะห์ Q-point |
| `GET` | `/health` | JSON `{"status": "ok"}` |

หน้าเว็บประกอบด้วย case selector, quick links ทั้ง 9 กรณี, ฟอร์ม input, ผล Q-point,
ตารางสมการ, กราฟทั้งสองแบบ, schematic, คำอธิบายวิธีใช้, coverage และ model limits

## ใช้งาน CLI เดิม (Lab 05)

### Transfer characteristic

```powershell
python -m src.cli transfer --idss 8 --vp -4 --steps 41 --out outputs/transfer_curve.png
python -m src.cli transfer --idss 8 --vp -4 --vgs -2
```

### Self-bias Q-point

```powershell
python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --plot outputs/qpoint_on_curve.png
```

ตัวอย่างผลรันจริง:

```text
Self-bias Q point (N-channel JFET)
  Inputs : IDSS = 8 mA, VP = -4 V, VDD = 15 V, RD = 2 kOhm, RS = 1 kOhm
  IDQ    : 2.000 mA
  VGSQ   : -2.000 V  (= -IDQ * RS)
  VDSQ   : 9.000 V  (= VDD - IDQ * (RD + RS))
  VGS-VP : 2.000 V  (minimum VDS for saturation)
  Region : SATURATION
  Status : OK - Q point is inside the Shockley saturation region
```

| Exit code | ความหมาย |
|---|---|
| `0` | สำเร็จ (Q-point อยู่ใน saturation) |
| `2` | input ผิดขอบเขต (เช่น `VP` ติดบวก, `RS = 0`) |
| `3` | คำนวณได้แต่โมเดลใช้ไม่ได้ (ต้องอ่าน WARNING) |

## ทดสอบและตรวจสอบ

```powershell
python -m unittest discover -v
python -m src.verify_ee_cases
python -m src.verify_cases
```

- `python -m unittest discover -v` — unit tests ทั้ง Lab 05 เดิม (33 tests) และ Lab 06
- `python -m src.verify_ee_cases` — ตรวจ EE01–EE09, sensitivity S1–S3 และ model limits L1–L3
- `python -m src.verify_cases` — สคริปต์ตรวจเดิมของ Lab 05 (7/7)

## แบบจำลองและข้อจำกัด

- **JFET:** `ID = IDSS(1 − VGS/VP)²` เมื่อ `VP < VGS ≤ 0`; `VGS > 0` ถูกปฏิเสธ
- **d-MOSFET:** Shockley equation เดียวกัน แต่ยอมให้ `VGS > 0` ได้
- **e-MOSFET:** `ID = K(VGS − VT)²` เมื่อ `VGS > VT`; `VGS ≤ VT` เป็น cutoff (`ID = 0`)
- **Saturation check:** `VDS ≥ VGS − VP` (JFET/d-MOSFET) หรือ `VDS ≥ VGS − VT` (e-MOSFET)
- **Cutoff/Triode:** แสดง WARNING และไม่ให้สถานะ `MODEL_VALID`; `MODEL_VALID` แสดงเฉพาะ
  conducting saturation Q-point เท่านั้น
- **Voltage divider:** `VG = VDD·R2/(R1 + R2)` (IG≈0), `VGS = VG − ID·RS`
- **Feedback:** `VGS ≈ VG = VD = VDD − ID·RD` (IG≈0; เปลี่ยน RG ไม่เปลี่ยน Q-point ในอุดมคติ)
- ไม่รวม P-channel, AC analysis, temperature effect, SPICE

## เอกสาร

- [`docs/validation.md`](docs/validation.md) — หลักฐานการตรวจสอบ Lab 05 (J1–J7) และ Lab 06 (EE01–EE09)
- [`docs/ideas.md`](docs/ideas.md) — แนวคิดก่อนใช้ AI และผลการ review (Lab 05)
- [`docs/design.md`](docs/design.md) — requirements, acceptance criteria, I/O contract (Lab 05)
- [`docs/superpowers/specs/2026-12-22-lab06-fet-qpoint-web-design.md`](docs/superpowers/specs/2026-12-22-lab06-fet-qpoint-web-design.md) — Lab 06 design
- [`docs/superpowers/plans/2026-12-22-lab06-fet-qpoint-web.md`](docs/superpowers/plans/2026-12-22-lab06-fet-qpoint-web.md) — Lab 06 implementation plan

## โครงสร้าง

```
jfet-analyzer/
├── run_web.py           # entry point ของ Flask web app (127.0.0.1:5000)
├── src/
│   ├── errors.py        # InputError
│   ├── jfet_model.py    # Lab 05 Shockley transfer + curve + plot
│   ├── self_bias.py     # Lab 05 Q-point (bisection) + operating region
│   ├── cli.py           # Lab 05 command line interface
│   ├── fet_core.py      # Lab 06 shared FET device models (JFET/dMOSFET/eMOSFET)
│   ├── bias_cases.py    # Lab 06 EE01–EE09 metadata + solver + steps
│   ├── charts.py        # Lab 06 SVG transfer/bias line + load line charts
│   ├── schematics.py    # Lab 06 SVG schematic per device/bias
│   ├── web.py           # Lab 06 Flask app factory and routes
│   ├── verify_cases.py  # Lab 05 verification script
│   └── verify_ee_cases.py # Lab 06 verification script
├── templates/           # base.html, index.html, error.html (Jinja, no JS)
├── static/style.css     # responsive styling
├── tests/               # unittest
├── docs/
└── outputs/
```
