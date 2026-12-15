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
