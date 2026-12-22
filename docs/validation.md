# Validation — JFET Bias Checker

วันที่รัน: 2026-12-15 · Python 3.10.11 · matplotlib 3.10.9
คำสั่งที่ใช้สร้างหลักฐานทั้งหมดในไฟล์นี้:

```powershell
python -m src.cli transfer --idss 8 --vp -4 --steps 41 --out outputs/transfer_curve.png
python -m src.cli transfer --idss 8 --vp -4 --vgs -2
python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --plot outputs/qpoint_on_curve.png
python -m src.cli qpoint --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1
python -m src.verify_cases
python -m unittest discover
```

## 1. Transfer characteristic (Shockley)

`I_D = I_DSS (1 - V_GS / V_P)^2` ในช่วง `V_P ≤ V_GS ≤ 0`; `I_D = 0` เมื่อ `V_GS ≤ V_P`

| Case | Input | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| J1 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = 8.000 mA` (= IDSS) | `ID = 8.000 mA` | **PASS** |
| J2 | `IDSS=8 mA, VP=-4 V, VGS=-4 V` (= VP, cutoff) | `ID = 0.000 mA` + สถานะ Cutoff | `ID = 0.000 mA`, `Status : CUTOFF` | **PASS** |
| J3 | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 2.000 mA` (คำนวณมือด้านล่าง) | `ID = 2.000 mA` | **PASS** |

### หลักฐานจาก CLI (ไม่ใช่แค่จาก unit test)

```text
$ python -m src.cli transfer --idss 8 --vp -4 --vgs -2
Transfer characteristic: IDSS = 8 mA, VP = -4 V
  VGS    : -2.000 V
  ID     : 2.000 mA
  Status : VALID (VP <= VGS <= 0)

   VGS (V) |    ID (mA)
-----------------------
    -4.000 |      0.000
    ...
     0.000 |      8.000

Plot written to outputs/transfer_curve.png
(exit code 0)
```

```text
$ python -m src.cli transfer --idss 8 --vp -4 --vgs -4
Transfer characteristic: IDSS = 8 mA, VP = -4 V
  VGS    : -4.000 V
  ID     : 0.000 mA
  Status : CUTOFF (VGS <= VP, device is in cutoff)

   ... ตารางเส้นโค้งเดียวกัน ...
(exit code 0)
```

```text
$ python -m src.cli transfer --idss 8 --vp -4 --vgs 1
ERROR: VGS = 1.0 V is outside this model; only VP <= VGS <= 0 is supported.
(exit code 2)
```

### การคำนวณมือกรณี J3

```
I_D = I_DSS (1 - V_GS/V_P)^2
    = 8 (1 - (-2)/(-4))^2
    = 8 (1 - 0.5)^2
    = 8 (0.25)
    = 2.000 mA
```

โปรแกรมรายงาน `2.000 mA` ตรงกับค่าที่คำนวณมือ

## 2. Self-bias Q-point

สมการที่ใช้: `V_GS = -I_D R_S`, `V_DS = V_DD - I_D (R_D + R_S)`,
เงื่อนไข saturation: `V_DS ≥ V_GS - V_P`

| Case | Input | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V`, Saturation | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V`, `SATURATION`, exit 0 | **PASS** |
| J5 | เปลี่ยนเฉพาะ `VDD=6 V` | ต้องมี WARNING เพราะไม่ผ่านเงื่อนไข saturation | `VDSQ=0.000 V`, `TRIODE`, `WARNING: VDS = 0.000 V < VGS - VP = 2.000 V`, exit 3 | **PASS** |
| J6 | `VP=+4 V` และ `VGS=+1 V` | `InputError` ทั้งสองกรณี | rejected ทั้งคู่, exit 2 | **PASS** |
| J7 | `IDSS=inf` และ `VGS=nan` | `InputError` ทั้งสองกรณี (ค่าอนันต์/ไม่ใช่ตัวเลขต้องไม่ถูกคำนวณต่อ) | rejected ทั้งคู่, exit 2 | **PASS** |

### การคำนวณมือกรณี J4 (พร้อมเหตุผลการเลือกราก)

จาก `V_GS = -I_D R_S = -I_D (kΩ)` แทนใน Shockley (`VP = -4 V`):

```
I_D = 8 (1 - V_GS/(-4))^2
I_D = 8 (1 + V_GS/4)^2
I_D = 8 (1 - I_D/4)^2
2 I_D = 16 - 8 I_D + I_D^2
I_D^2 - 10 I_D + 16 = 0
(I_D - 8)(I_D - 2) = 0  ->  I_D = 8 mA  หรือ  I_D = 2 mA
```

**การเลือกราก:** ราก `I_D = 8 mA` ให้ `V_GS = -8 V` ซึ่งต่ำกว่า `VP = -4 V`
อุปกรณ์จึงอยู่ใน cutoff ไม่ใช่ saturation → **ไม่ใช่รากทางฟิสิกส์**
ราก `I_D = 2 mA` ให้ `V_GS = -2 V` อยู่ในช่วง `-4 ≤ V_GS ≤ 0` → **physical root**

โปรแกรมไม่ได้เลือกรากด้วยการแทนค่าแล้วตรวจทีหลัง แต่หา root ของ
`g(I_D) = I_D − I_Shockley(−I_D R_S)` ด้วย bisection บน `[0, IDSS]` โดย
`I_Shockley` เป็นฟังก์ชัน **piecewise** ที่คืน `0` เมื่อ `V_GS ≤ VP`
ผลคือ `g(8 mA) = 8 − 0 = 8 > 0` (ไม่ใช่ราก) และ bisection ลู่เข้าที่ `2 mA`

การแยกด้วย bracket อย่างเดียว *ไม่พอ* — เมื่อ `RS = 10 kΩ` รากทั้งสองของ
สมการกำลังสองคือ `0.32 mA` และ `0.50 mA` ซึ่งอยู่ **ภายใน** `[0, IDSS]` ทั้งคู่
แต่ `0.50 mA` ให้ `V_GS = -5 V < VP` จึงต้องถูกตัดออกด้วย piecewise transfer
ไม่ใช่ด้วยช่วงของ bracket (มี regression test:
`tests/test_self_bias.py::test_large_rs_uses_piecewise_cutoff`)

ตรวจต่อ:

```
V_GS = -2.000 mA × 1 kΩ = -2.000 V          ✓ ตรงกับ VGSQ ที่โปรแกรมรายงาน
V_DS = 15 - 2.000 × (2 + 1)  = 9.000 V      ✓ ตรงกับ VDSQ
V_GS - V_P = -2 - (-4) = 2.000 V
9.000 V ≥ 2.000 V                           -> Saturation ✓
```

### กรณี J5 (VDD = 6 V)

```
V_DS = 6 - 2.000 × (2 + 1) = 0.000 V
V_GS - V_P = 2.000 V
0.000 V < 2.000 V  -> ไม่ผ่านเงื่อนไข saturation
```

โปรแกรมจึงรายงาน `Region: TRIODE` และขึ้น `WARNING` ไม่ใช่ Success (exit code 3)

## 3. ผลรันสคริปต์ตรวจสอบ

```
CASE | INPUT                                              | EXPECTED               | OBSERVED                                              | RESULT
-----+----------------------------------------------------+------------------------+-------------------------------------------------------+-------
J1   | IDSS=8 mA, VP=-4 V, VGS=0 V                        | ID = 8.000 mA          | ID = 8.000 mA                                         | PASS
J2   | IDSS=8 mA, VP=-4 V, VGS=-4 V                       | ID = 0.000 mA          | ID = 0.000 mA                                         | PASS
J3   | IDSS=8 mA, VP=-4 V, VGS=-2 V                       | ID = 2.000 mA          | ID = 2.000 mA                                         | PASS
J4   | VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V | VDD=15 V -> SATURATION | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION | PASS
J5   | VDD=6 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V  | VDD=6 V -> TRIODE      | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=0.000 V, TRIODE     | PASS
J6   | VP=+4 V and VGS=+1 V                               | InputError for all     | rejected: VP = +4 V, VGS = +1 V                       | PASS
J7   | IDSS=inf and VGS=nan                               | InputError for all     | rejected: IDSS = inf, VGS = nan                       | PASS

7/7 cases passed
```

## 4. Unit test suite

```
python -m unittest discover
Ran 33 tests in 0.665s
OK
```

## 5. กราฟที่ใช้เป็นหลักฐาน

| ไฟล์ | คำสั่งที่สร้าง |
|---|---|
| `outputs/transfer_curve.png` | `python -m src.cli transfer --idss 8 --vp -4 --steps 41` |
| `outputs/qpoint_on_curve.png` | `python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --plot outputs/qpoint_on_curve.png` |

ทั้งสองไฟล์มีแกน `V_GS (V)` และ `I_D (mA)` ครบ และไฟล์ที่สองมีจุด Q อยู่บนเส้นโค้ง

## 6. ข้อจำกัดของแบบจำลอง (Model Limits)

- เป็นแบบจำลอง DC แบบอุดมคติ ไม่รวม `r_d`, capacitance, temperature effect
- สมการ Shockley ใช้ได้เฉพาะ `V_P ≤ V_GS ≤ 0` และเมื่อ `V_DS ≥ V_GS - V_P`
- ไม่รองรับ `V_GS > 0` (junction forward bias) และไม่รองรับ P-channel JFET
- ค่า `I_DSS` และ `V_P` ที่ใช้เป็นค่าที่ผู้ใช้ป้อน ไม่ได้วัดจากอุปกรณ์จริง

---

# Validation — Lab 06 (FET Bias & Q-Point Web App)

วันที่รัน: 2026-12-22 · Python 3.10.11 · Flask 3.1.3 · matplotlib 3.10.9
รูปแบบ: analytical equation model (ไม่ใช่ SPICE) · server-rendered HTML + inline SVG, no JavaScript

คำสั่งที่รันจริง:

```powershell
python -m unittest discover -v
python -m src.verify_ee_cases
python -m src.verify_cases
python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
python run_web.py
```

## L6.1 สรุปผลรันคำสั่งตรวจสอบ

```text
$ python -m unittest discover -v
Ran 128 tests in 0.847s
OK

$ python -m src.verify_ee_cases
15/15 cases passed

$ python -m src.verify_cases
7/7 cases passed

$ python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
Self-bias Q point (N-channel JFET)
  Inputs : IDSS = 8 mA, VP = -4 V, VDD = 15 V, RD = 2 kOhm, RS = 1 kOhm
  IDQ    : 2.000 mA
  VGSQ   : -2.000 V  (= -IDQ * RS)
  VDSQ   : 9.000 V  (= VDD - IDQ * (RD + RS))
  VGS-VP : 2.000 V  (minimum VDS for saturation)
  Region : SATURATION
  Status : OK - Q point is inside the Shockley saturation region
```

`python -m src.verify_ee_cases` ครอบคลุม EE01–EE09 (9 cases), sensitivity S1–S3
(3 cases) และ model limits L1–L3 (3 cases) รวม 15 cases; ผลจริงทุก case เป็น PASS

## L6.2 EE01–EE09: ผลคำนวณจริงเทียบกับค่าอ้างอิง/คำนวณมือ

| Case | Device / Bias | Default inputs (V, kΩ, mA, mA/V²) | Expected (hand/reference) | Observed (real solver) | Result |
|---|---|---|---|---|---|
| EE01 | N-channel JFET · Fixed | VDD=15, RD=2, IDSS=8, VP=-4, VG=-2 | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=11.000 V, SATURATION | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=11.000 V, SATURATION | **PASS** |
| EE02 | N-channel JFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION | **PASS** |
| EE03 | N-channel JFET · Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4 | VG=3 V, IDQ≈4.127 mA, VGSQ≈-1.127 V, VDSQ≈6.746 V, SATURATION | IDQ=4.127 mA, VGSQ=-1.127 V, VDSQ=6.746 V, SATURATION (VG=3.000, VS=4.127, VD=10.873) | **PASS** |
| EE04 | N-channel d-MOSFET · Fixed | VDD=15, RD=0.5, IDSS=8, VP=-4, VG=+1 | IDQ=12.500 mA, VGSQ=1.000 V, VDSQ=8.750 V, SATURATION | IDQ=12.500 mA, VGSQ=1.000 V, VDSQ=8.750 V, SATURATION | **PASS** |
| EE05 | N-channel d-MOSFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, SATURATION | **PASS** |
| EE06 | N-channel d-MOSFET · Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=-4 | VG=3 V, IDQ≈11.266 mA, VGSQ≈0.747 V, VDSQ≈7.114 V, SATURATION | IDQ=11.266 mA, VGSQ=0.747 V, VDSQ=7.114 V, SATURATION (VG=3.000, VS=2.253, VD=9.367) | **PASS** |
| EE07 | N-channel e-MOSFET · Fixed | VDD=15, RD=2, VT=2, K=1, VG=4 | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=7.000 V, SATURATION | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=7.000 V, SATURATION | **PASS** |
| EE08 | N-channel e-MOSFET · Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | VG=5 V, physical root IDQ=2.000 mA, VGSQ=4.000 V, VDSQ=10.000 V, SATURATION | IDQ=2.000 mA, VGSQ=4.000 V, VDSQ=10.000 V, SATURATION | **PASS** |
| EE09 | N-channel e-MOSFET · Feedback | VDD=12, RD=2, VT=2, K=1, RG=10000 | physical root IDQ=4.000 mA, VGSQ=VG=VD=4.000 V, VDSQ=4.000 V, SATURATION | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=4.000 V, SATURATION (VG=4.000, VS=0.000, VD=4.000) | **PASS** |

## L6.3 ตัวอย่างการคำนวณมืออย่างน้อย 3 ครอบครัว

### 1) EE02 — N-channel JFET self-bias

Bias relation: `VGS = -ID·RS = -ID × 1 kΩ = -ID` (V, mA)
Shockley: `ID = IDSS(1 - VGS/VP)² = 8(1 - VGS/(-4))²`

แทน `VGS = -ID`:

```text
ID = 8(1 + VGS/4)²
ID = 8(1 - ID/4)²
ID = 8 - 4ID + 0.5ID²
0.5ID² - 5ID + 8 = 0  ->  ID² - 10ID + 16 = 0
(ID - 8)(ID - 2) = 0  ->  ID = 8 mA หรือ 2 mA
```

- `ID = 8 mA` → `VGS = -8 V < VP = -4 V` → อยู่นอก conducting region (cutoff) ไม่ใช่รากฟิสิคัล
- `ID = 2 mA` → `VGS = -2 V` อยู่ใน `-4 ≤ VGS ≤ 0` → **physical root**
- `VDS = VDD - ID(RD + RS) = 15 - 2(2 + 1) = 9.000 V`
- Saturation: `VDS ≥ VGS - VP` → `9.000 ≥ -2 - (-4) = 2.000 V` ✓

### 2) EE04 — N-channel d-MOSFET fixed bias (VGS บวกได้)

`VGS = VG = +1 V`; d-MOSFET ใช้ Shockley และยอมให้ `VGS > 0`:

```text
ID = 8(1 - VGS/VP)² = 8(1 - 1/(-4))² = 8(1 + 0.25)²
   = 8(1.5625) = 12.500 mA
VDS = VDD - ID·RD = 15 - 12.500 × 0.5 = 8.750 V
VGS - VP = 1 - (-4) = 5.000 V
8.750 V ≥ 5.000 V  ->  SATURATION ✓
```

### 3) EE06 — N-channel d-MOSFET voltage-divider bias

```text
VG = VDD·R2/(R1 + R2) = 15 × 100/(400 + 100) = 3.000 V
VGS = VG - ID·RS = 3 - ID × 0.2
ID = 8(1 - VGS/(-4))² = 8(1 + VGS/4)²
```

แก้สมการด้วย bisection (piecewise cutoff) ได้:

```text
IDQ = 11.2656... ≈ 11.266 mA
VGSQ = 3 - 11.2656 × 0.2 = 0.7469... ≈ 0.747 V
ตรวจ Shockley: 8(1 + 0.7469/4)² = 8(1.1867)² ≈ 11.266 mA ✓
VDS = 15 - 11.2656 × (0.5 + 0.2) = 7.114 V
VGS - VP = 0.747 - (-4) = 4.747 V
7.114 V ≥ 4.747 V  ->  SATURATION ✓
```

### 4) EE08 — N-channel e-MOSFET voltage-divider bias (เลือกรากทางฟิสิกส์)

```text
VG = 15 × 100/(200 + 100) = 5.000 V
VGS = VG - ID·RS = 5 - 0.5ID
ID = K(VGS - VT)² = 0.5(VGS - 2)² = 0.5(3 - 0.5ID)²
0.125ID² - 2.5ID + 4.5 = 0  ->  ID² - 20ID + 36 = 0
(ID - 2)(ID - 18) = 0  ->  ID = 2 mA หรือ 18 mA
```

- `ID = 18 mA` → `VGS = 5 - 9 = -4 V < VT = 2 V` → ไม่ conducting (cutoff) ตัดทิ้ง
- `ID = 2 mA` → `VGS = 5 - 1 = 4 V > VT = 2 V` → **physical root**
- `VDS = 15 - 2(2 + 0.5) = 10.000 V`; `VGS - VT = 4 - 2 = 2.000 V`; `10.000 ≥ 2.000` → SATURATION ✓

### 5) EE09 — N-channel e-MOSFET drain-to-gate feedback (RG ไม่มีผล DC ในอุดมคติ)

`IG≈0` ดังนั้น `VG = VD` และ `VGS = VG = VD = VDD - ID·RD = 12 - 2ID`:

```text
ID = K(VGS - VT)² = 1(12 - 2ID - 2)² = (10 - 2ID)²
4ID² - 41ID + 100 = 0
ID = (41 ± √(1681 - 1600))/8 = (41 ± 9)/8  ->  ID = 6.25 mA หรือ 4 mA
```

- `ID = 6.25 mA` → `VGS = 12 - 12.5 = -0.5 V < VT = 2 V` → ไม่ conducting ตัดทิ้ง
- `ID = 4 mA` → `VGS = 12 - 8 = 4 V > VT = 2 V` → **physical root**
- `VDS = VG = 4.000 V`; `VGS - VT = 2.000 V`; `4.000 ≥ 2.000` → SATURATION ✓
- เปลี่ยน `RG` จาก 10000 kΩ เป็น 100 kΩ: Q-point เท่าเดิมทุกค่า (test `test_ee09_rg_has_no_ideal_dc_effect`)

## L6.4 Sensitivity evidence (ผลรันจริง)

| Case | การเปลี่ยน | Before (default) | After (actual) | ทิศทาง |
|---|---|---|---|---|
| S1 | EE02 `RS` 1 → 1.5 kΩ | IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V | IDQ=1.509 mA, VGSQ=-2.263 V, VDSQ=9.720 V | RS สูงขึ้น → ID ลดลง, VGS ลบมากขึ้น, VDS สูงขึ้น; ตรวจ `VGS = -ID·RS` ผ่าน |
| S2 | EE07 `VG` 4 → 3 V | IDQ=4.000 mA, VDSQ=7.000 V | IDQ=1.000 mA, VDSQ=13.000 V | VG ลดลง → overdrive (VGS-VT) จาก 2 เป็น 1 V → ID ลดลง 4 เท่า |
| S3 | EE07 `VT` 2 → 3 V | IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=7.000 V | IDQ=1.000 mA, VGSQ=4.000 V, VDSQ=13.000 V | VT สูงขึ้น → overdrive ลดลง → ID ลดลง 4 เท่า |

## L6.5 Model limits evidence

| Limit case | Input | Expected | Observed (actual) | Result |
|---|---|---|---|---|
| L1 Triode | EE02 VDD 15 → 6 V | TRIODE warning, ไม่ใช่ conducting saturation | `status=TRIODE`, `model_valid=False`, `VDSQ=0.000 V` (< `VGS-VP=2.000 V`), messages=1 (`WARNING: VDS = 0.000 V < VGS - VP = 2.000 V; the saturation model is not applicable.`), web badge `WARNING · TRIODE`, ไม่มี `MODEL_VALID` | **PASS** |
| L2 Cutoff | EE07 VG 4 → 1 V (< VT=2 V) | CUTOFF warning, IDQ=0, ไม่มี `MODEL_VALID` | `status=CUTOFF`, `IDQ=0.000 mA`, `VGSQ=1.000 V`, `VDSQ=15.000 V`, `model_valid=False`, warning `WARNING: IDQ ≈ 0 mA; device is in cutoff and has no conducting saturation Q point.`, web badge `WARNING · CUTOFF`, chart ใช้ `cutoff-point` ไม่มี `qpoint` | **PASS** |
| L3 Invalid JFET | EE01 VG 1 V | `InputError` / HTTP 400 | rejected: `EE01: VGS = VG = 1 V > 0 is outside the N-channel JFET model (requires VP <= VGS <= 0).`; HTTP POST ตอบ 400 | **PASS** |
| Invalid params | EE02 VP=4, EE07 K=0, EE08 R1=0, EE02 RS=0, EE09 RG=0, EE02 VDD=`abc`, field ว่าง | HTTP 400 error page, ไม่มี `<svg`/`MODEL_VALID` | tests และ HTTP จริงยืนยัน 400; body มีเฉพาะ error message ไม่มีกราฟ/ค่า Q-point | **PASS** |
| HTML escaping | GET `/?case=<script>alert(1)</script>`, POST `vdd=<script>...`, `case=<script>...` | 400 และไม่ reflect raw script | 400; body มี `&lt;script&gt;`, ไม่มี `<script>alert(1)</script>` | **PASS** |

## L6.6 Graph, schematic และ browser evidence

Graphs (server-side SVG, ตรวจทั้ง unit test และ browser จริง):

- Transfer chart root: `data-role="transfer-bias-chart"`, มี `data-xmin/xmax/ymin/ymax`,
  `data-plot-left/right/top/bottom`; curve `data-role="transfer-curve"` labels `data-model="shockley"`
  (JFET/d-MOSFET) หรือ `data-model="emosfet"`, bias line `data-role="bias-line"` with
  `data-formula` = `VGS=VG` (fixed), `VGS=-ID*RS` (self), `VGS=VG-ID*RS` (divider),
  `VGS=VDD-ID*RD` (feedback). Q marker uses `data-role="qpoint"` + `data-q-vgs`,
  `data-q-id`; cutoff uses `data-role="cutoff-point"` + `data-q-id="0"`.
- Load line chart root: `data-role="load-line-chart"` with axes `VDS (V)` / `ID (mA)`;
  line `data-role="load-line"` with `data-intercept-vds` = VDD, `data-intercept-id` =
  VDD/(RD+RS); Q marker uses `data-role="qpoint"` + `data-q-vds`, `data-q-id`.
- Test `test_ee02_q_marker_coordinates_match_plot_mapping` and
  `test_load_line_q_coordinates_match_plot_mapping` ตรวจว่า `cx`/`cy` ของ Q marker
  ตรงกับ mapping จาก `data-xmin/xmax/ymin/ymax` และ plot box
- Sensitivity test ตรวจว่า bias line path `d` และ Q marker เปลี่ยนเมื่อ `RS` เปลี่ยน
  (EE02) และ curve `d`/Q เปลี่ยนเมื่อ `VT` เปลี่ยน (EE07)
- Schematic: root `data-role="schematic"` + `data-family` + `data-bias`; device symbol
  มี `jfet-gate-arrow` (JFET), `insulated-gate` + `continuous-channel` (d-MOSFET),
  `insulated-gate` + `broken-channel` (e-MOSFET); component `data-component` ตรงกับ bias
  (Fixed: RD+VG; Self: RD+RS+RG; Divider: R1+R2+RD+RS; Feedback: RD+RG + `data-connection="drain-gate"`)

จริง HTTP server checks (`python run_web.py` ที่ `http://127.0.0.1:5000`):

```text
GET /health -> 200 {"status":"ok"}
GET /?case=EE01 .. EE09 -> 200 ทุกกรณี; MODEL_VALID=True; transfer/load/schematic chart roles ครบ
POST /analyze EE02 rs=1.5 -> 200; contains 1.509=True
POST /analyze EE02 rs=0 -> HTTP 400; <svg=False; MODEL_VALID=False; body has Error message
GET /static/style.css -> 200 (6690 bytes)
```

**Playwright MCP: NOT RUN**

**Browser actually used:** OpenCode in-app Chromium browser (`tools.browser.*`), connected to
the real local Flask server `http://127.0.0.1:5000` (not Flask test client):

1. เปิด `http://127.0.0.1:5000/?case=EE02`
   - Title: `Lab 06 — FET Bias & Q-Point Analyzer`
   - Badge: `MODEL_VALID · SATURATION`
   - Stats: `IDQ (mA) 2.000`, `VGSQ (V) -2.000`, `VDSQ (V) 9.000`, `VG (V) 0.000`,
     `VS (V) 2.000`, `VD (V) 11.000`
   - Q marker: `data-q-vgs="-2.000000"`, `data-q-id="2.000000"`
   - Rendered SVGs: transfer-bias-chart (689×452), load-line-chart (689×452),
     schematic (689×399)
2. เปิด `http://127.0.0.1:5000/?case=EE07` → แก้ `VG` เป็น `1` → กด Enter ในฟอร์ม
   - URL: `/analyze`; Badge: `WARNING · CUTOFF`
   - Warning: `WARNING: IDQ ≈ 0 mA; device is in cutoff and has no conducting saturation Q point.`
   - `qpoint` count=0, `cutoff-point` count=2 (transfer + load line), ไม่มีข้อความ `MODEL_VALID` ใน body
3. เปิด `http://127.0.0.1:5000/?case=EE02` → แก้ `RS` เป็น `1.5` → กด Enter
   - Badge ยังเป็น `MODEL_VALID · SATURATION`; Stats เปลี่ยนเป็น `IDQ 1.509`, `VGSQ -2.263`,
     `VDSQ 9.720`, `VS 2.263`, `VD 11.983`
   - Q marker: `data-q-id="1.508644"`, `data-q-vgs="-2.262966"`
   - Bias line `d`: `M 618.00 352.00 L 74.00 222.43` → `M 618.00 352.00 L 74.00 265.62`
     (กราฟและ Q marker อัปเดตจาก input จริง)

## L6.7 ข้อจำกัดของ Lab 06

- เป็น analytical DC model แบบอุดมคติ ไม่รวม `r_d`, capacitance, temperature, SPICE
- JFET จำกัด `VP < VGS ≤ 0`; d-MOSFET ยอม `VGS > 0`; e-MOSFET เป็น enhancement mode (`VT > 0`)
- `MODEL_VALID` แสดงเฉพาะกรณี conducting saturation Q-point; CUTOFF/TRIODE แสดง WARNING
  และไม่มีสถานะ `MODEL_VALID` (กราฟยังแสดงจุดที่คำนวณได้พร้อม warning/cutoff marker)
- ไม่ใช้ JavaScript ฝั่ง client; ทุกกราฟเป็น inline SVG ที่สร้างจาก calculation ฝั่ง server
- ไม่ได้รัน Playwright MCP; หลักฐาน browser มาจาก OpenCode in-app Chromium ตามที่ระบุข้างต้น
- Post-review fixes (SVG & solver): load-line auto-scales negative `VDSQ`, titles/marker labels fit inside the 640-px viewBox with `text-anchor="end"` fallback, warning banner sits in its own row (`_HEIGHT = 442`) without overlapping x-axis ticks, schematic removes duplicated `RD` rect/label, N-channel MOSFET arrows point inward toward the channel, fixed-bias source polarity follows the sign of `VG`, and solver checks finiteness for derived voltages (`VG`, `VS`, `VD`, `VGSQ`, `VDSQ`, `VDS(sat)`, divider `R1+R2`) plus relative bisection convergence. (Browser evidence above was collected prior to those SVG polish edits; post-fix checks ran via unit tests including viewBox bounds/overlap/polarity/arrow assertions and XML parsing of all 27 SVGs.)
