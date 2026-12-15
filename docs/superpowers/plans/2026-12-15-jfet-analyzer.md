# JFET Bias Checker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Python CLI ที่คำนวณ N-channel JFET transfer curve, หา self-bias Q-point, ตรวจ operating region และสร้างกราฟที่มีหน่วยครบ พร้อมหลักฐาน validation J1–J6

**Architecture:** แยก 3 โมดูลตามหน้าที่ — `jfet_model` (ฟิสิกส์ transfer + กราฟ), `self_bias` (แก้สมการ self-bias ด้วย bisection + ตัดสิน region), `cli` (parsing/validation/การแสดงผล) ทุกค่าอยู่ในหน่วย mA / kΩ / V

**Tech Stack:** Python 3.10 (stdlib `argparse`, `unittest`), matplotlib 3.10 (backend `Agg`)

**Spec:** `docs/design.md`

## Global Constraints

- หน่วย: กระแส mA, ความต้านทาน kΩ, แรงดัน V — ทุก output ต้องมีหน่วยกำกับ
- `VP` ต้องติดลบเสมอ (`VP = VGS(off) < 0`); `VGS > 0` และ `VP >= 0` เป็น error ไม่ใช่ warning
- Shockley: `ID = IDSS * (1 - VGS/VP)^2` ใช้เฉพาะ `VP <= VGS <= 0`; `VGS <= VP` → `ID = 0`
- Saturation condition: `VDS >= VGS - VP`; ถ้าไม่ผ่านต้องรายงาน `valid = false` + WARNING
- dependency: Python stdlib + matplotlib เท่านั้น (ห้ามเพิ่ม Pandas/SciPy/Flask)
- ห้าม hard-code ผลลัพธ์ในเส้นทางคำนวณ; ค่าคงที่ในเทสต์ได้
- graph backend ต้องเป็น `Agg` เพื่อให้รันได้โดยไม่มีหน้าต่าง

## Review Focus

- `VP` ที่ติดลบแต่ผู้ใช้พิมพ์ค่าบวก → ต้องได้ error ชัดเจน ไม่ใช่ curve กลับด้าน
- `VGS` ต่ำกว่า `VP` (ลึกกว่า cutoff) → ต้องได้ `0.0` ไม่ใช่ค่ากำลังสองที่ติดบวก
- `RS = 0` → ไม่ใช่ self-bias; ต้องปฏิเสธ ไม่ใช่หารศูนย์
- `VDD` ต่ำจน `VDS` ไม่ถึง `VGS - VP` → ต้อง WARNING ไม่ใช่ Success
- ค่าที่ป้อนเป็น 0 หรือติดลบสำหรับ `IDSS`/`VDD` → error ก่อนคำนวณ

---

### Task 1: Scaffold โปรเจกต์ + เอกสารตั้งต้น

**Files:**
- Create: `.gitignore`, `requirements.txt`, `README.md`, `src/__init__.py`, `docs/ideas.md`

**Interfaces:**
- Produces: โครงโฟลเดอร์ `src/`, `docs/`, `outputs/`, `tests/` ที่ task ถัดไปใช้

- [ ] **Step 1: สร้างไฟล์ `.gitignore`**

```gitignore
__pycache__/
*.pyc
.venv/
.pytest_cache/
```

- [ ] **Step 2: สร้าง `requirements.txt`**

```
matplotlib>=3.10
```

- [ ] **Step 3: สร้าง `src/__init__.py`** (ไฟล์ว่าง) และโฟลเดอร์ `outputs/`, `tests/`, `docs/`

- [ ] **Step 4: เขียน `docs/ideas.md`** แบ่ง 2 หัวข้อ `## Before AI` (ผู้ใช้, ปัญหา, Inputs, Outputs, ข้อควรระวังทาง EE) และ `## AI Review` (≥ 2 ข้อ พร้อมเหตุผลยอมรับ/ปฏิเสธ)

- [ ] **Step 5: เขียน `README.md`** มีชื่อโปรเจกต์, วิธีติดตั้ง, คำสั่งรัน, ตัวอย่าง output, ขอบเขต

- [ ] **Step 6: Commit**

```bash
git add .gitignore requirements.txt README.md src/__init__.py docs/ideas.md
git commit -m "chore: scaffold jfet-analyzer project"
```

---

### Task 2: Transfer model — validation + กระแสที่จุดใดจุดหนึ่ง

**Files:**
- Create: `src/errors.py`, `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Produces:
  - `src/errors.py`: `class InputError(ValueError)`
  - `src/jfet_model.validate_jfet_params(idss_ma: float, vp_v: float) -> None` (raise `InputError`)
  - `src/jfet_model.transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float` (คืน mA)

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน**

```python
import unittest
from src.errors import InputError
from src.jfet_model import transfer_current, validate_jfet_params


class TransferCurrentTest(unittest.TestCase):
    def test_at_zero_vgs_equals_idss(self):
        self.assertAlmostEqual(transfer_current(8, -4, 0), 8.0, places=9)

    def test_at_pinch_off_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -4), 0.0, places=9)

    def test_midpoint_matches_hand_calculation(self):
        # 8 * (1 - (-2/-4))**2 = 8 * 0.25 = 2 mA
        self.assertAlmostEqual(transfer_current(8, -4, -2), 2.0, places=9)

    def test_beyond_cutoff_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -5), 0.0, places=9)

    def test_positive_vgs_is_rejected(self):
        with self.assertRaises(InputError):
            transfer_current(8, -4, 1)

    def test_positive_vp_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(8, 4)

    def test_non_positive_idss_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(0, -4)
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่า fail**

Run: `python -m unittest tests.test_jfet_model -v`
Expected: ERROR `ModuleNotFoundError: No module named 'src.jfet_model'` (ยังไม่มีไฟล์)

- [ ] **Step 3: เขียน `src/errors.py`**

```python
class InputError(ValueError):
    """Raised when an input value is outside the range the model supports."""
```

- [ ] **Step 4: เขียน `src/jfet_model.py`**

`validate_jfet_params` ต้อง raise `InputError` เมื่อ `idss_ma <= 0` หรือ `vp_v >= 0` พร้อมข้อความระบุชื่อพารามิเตอร์และหน่วย
`transfer_current` เรียก `validate_jfet_params` ก่อน แล้ว:
- `vgs_v > 0` → raise `InputError` ระบุว่าอยู่นอกขอบเขต Lab
- `vgs_v <= vp_v` → คืน `0.0`
- มิฉะนั้นคืน `idss_ma * (1 - vgs_v / vp_v) ** 2`

- [ ] **Step 5: รันเทสต์ให้ผ่าน**

Run: `python -m unittest tests.test_jfet_model -v`
Expected: 7 tests OK

- [ ] **Step 6: Commit**

```bash
git add src/errors.py src/jfet_model.py tests/test_jfet_model.py tests/__init__.py
git commit -m "feat: add Shockley transfer model with range validation"
```

---

### Task 3: Transfer curve samples + กราฟ PNG

**Files:**
- Modify: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Consumes: `transfer_current(idss_ma, vp_v, vgs_v) -> float`
- Produces:
  - `transfer_curve(idss_ma: float, vp_v: float, steps: int = 41) -> list[tuple[float, float]]` (เรียงจาก `VP` ไป `0`)
  - `plot_transfer(points, out_path, idss_ma, vp_v, qpoint=None) -> str` คืน path ที่บันทึก

- [ ] **Step 1: เพิ่มเทสต์**

```python
class TransferCurveTest(unittest.TestCase):
    def test_curve_spans_pinch_off_to_zero(self):
        pts = transfer_curve(8, -4, steps=8)
        self.assertEqual(len(pts), 9)
        self.assertAlmostEqual(pts[0][0], -4.0, places=9)
        self.assertAlmostEqual(pts[-1][0], 0.0, places=9)

    def test_curve_endpoints_have_expected_current(self):
        pts = transfer_curve(8, -4, steps=8)
        self.assertAlmostEqual(pts[0][1], 0.0, places=9)
        self.assertAlmostEqual(pts[-1][1], 8.0, places=9)

    def test_curve_is_monotonic_increasing(self):
        currents = [i for _, i in transfer_curve(8, -4, steps=20)]
        self.assertEqual(currents, sorted(currents))

    def test_plot_writes_png(self):
        path = plot_transfer(transfer_curve(8, -4, steps=8), str(TMP_PNG), 8, -4)
        self.assertTrue(os.path.exists(path))
        self.assertGreater(os.path.getsize(path), 1000)
```

(`TMP_PNG` = `tempfile.mkdtemp()` + `"curve.png"` ที่ประกาศบนหัวไฟล์เทสต์)

- [ ] **Step 2: รันให้เห็น fail**

Run: `python -m unittest tests.test_jfet_model.TransferCurveTest -v`
Expected: FAIL/ERROR เพราะยังไม่มี `transfer_curve`/`plot_transfer`

- [ ] **Step 3: implement** — `transfer_curve` ใช้ `[vp_v + k*(0-vp_v)/steps for k in range(steps+1)]` แล้วเรียก `transfer_current`; `plot_transfer` ใช้ `matplotlib.use("Agg")`, แกน x "V_GS (V)", แกน y "I_D (mA)", ติด legend `IDSS = 8 mA, VP = -4 V`, ถ้ามี `qpoint` ให้ scatter จุดและ annotate `Q (2.00 mA, -2.00 V)`, `plt.close()` แล้วคืน path

- [ ] **Step 4: รันเทสต์ทั้งไฟล์ให้ผ่าน**

Run: `python -m unittest tests.test_jfet_model -v`
Expected: 11 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat: add transfer curve sampling and PNG plot"
```

---

### Task 4: Self-bias solver + operating region

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `transfer_current(idss_ma, vp_v, vgs_v) -> float`, `validate_jfet_params`
- Produces: `solve_qpoint(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict` โดย dict มี key
  `idq_ma`, `vgsq_v`, `vdsq_v`, `vds_min_sat_v`, `region` (`"SATURATION"|"TRIODE"|"CUTOFF"`), `valid` (bool), `messages` (list[str])

- [ ] **Step 1: เขียนเทสต์**

```python
class SolveQPointTest(unittest.TestCase):
    def test_reference_case_is_saturation(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 9.0, places=6)
        self.assertEqual(r["region"], "SATURATION")
        self.assertTrue(r["valid"])
        self.assertEqual(r["messages"], [])

    def test_low_supply_flags_triode_warning(self):
        r = solve_qpoint(6, 2, 1, 8, -4)
        self.assertEqual(r["region"], "TRIODE")
        self.assertFalse(r["valid"])
        self.assertEqual(len(r["messages"]), 1)
        self.assertIn("WARNING", r["messages"][0])

    def test_self_bias_equation_is_satisfied(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        self.assertAlmostEqual(r["vgsq_v"], -r["idq_ma"] * 1, places=9)

    def test_shockley_is_satisfied_at_solution(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        expected = transfer_current(8, -4, r["vgsq_v"])
        self.assertAlmostEqual(r["idq_ma"], expected, places=6)

    def test_zero_source_resistance_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(15, 2, 0, 8, -4)

    def test_non_positive_supply_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(0, 2, 1, 8, -4)

    def test_negative_rd_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(15, -1, 1, 8, -4)
```

- [ ] **Step 2: รันให้เห็น fail**

Run: `python -m unittest tests.test_self_bias -v`
Expected: ERROR `No module named 'src.self_bias'`

- [ ] **Step 3: implement** — validate `vdd_v > 0`, `rd_kohm >= 0`, `rs_kohm > 0` (raise `InputError` พร้อมชื่อพารามิเตอร์) ตามด้วย `validate_jfet_params`; แล้ว bisection 200 รอบบน `[0.0, idss_ma]` ของ `g(i) = i - transfer_current(idss_ma, vp_v, -i * rs_kohm)` (ใช้ transfer แบบ piecewise จึงไม่มีรากปลอม); จากนั้น `vgsq = -idq*rs`, `vdsq = vdd_v - idq*(rd_kohm + rs_kohm)`, `vds_min = vgsq - vp_v`; `region`: `CUTOFF` ถ้า `idq <= 1e-9`, `SATURATION` ถ้า `vdsq >= vds_min - 1e-9`, มิฉะนั้น `TRIODE` + message `WARNING: VDS = ... V < VGS - VP = ... V; Shockley saturation model is not applicable.`

- [ ] **Step 4: รันให้ผ่าน**

Run: `python -m unittest tests.test_self_bias -v`
Expected: 7 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: solve self-bias Q-point with bisection and region check"
```

---

### Task 5: CLI + สคริปต์ตรวจเคส J1–J6

**Files:**
- Create: `src/cli.py`, `src/verify_cases.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `solve_qpoint(...)`, `transfer_curve(...)`, `plot_transfer(...)`, `transfer_current(...)`
- Produces: `python -m src.cli transfer --idss 8 --vp -4 --steps 41` และ `python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1`; `cli.main(argv: list[str] | None = None) -> int` (0 สำเร็จ, 2 input error, 3 warning ที่ไม่ valid)

- [ ] **Step 1: เขียนเทสต์**

```python
class CliTest(unittest.TestCase):
    def test_qpoint_success_returns_zero(self):
        self.assertEqual(cli.main(["qpoint", "--idss", "8", "--vp", "-4",
                                   "--vdd", "15", "--rd", "2", "--rs", "1"]), 0)

    def test_qpoint_warning_case_is_not_success(self):
        self.assertEqual(cli.main(["qpoint", "--idss", "8", "--vp", "-4",
                                   "--vdd", "6", "--rd", "2", "--rs", "1"]), 3)

    def test_invalid_vp_returns_two(self):
        self.assertEqual(cli.main(["transfer", "--idss", "8", "--vp", "4"]), 2)

    def test_transfer_writes_plot(self):
        code = cli.main(["transfer", "--idss", "8", "--vp", "-4", "--steps", "10",
                         "--out", str(TMP_PNG)])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(TMP_PNG))
```

- [ ] **Step 2: รันให้เห็น fail**

Run: `python -m unittest tests.test_cli -v`
Expected: ERROR `No module named 'src.cli'`

- [ ] **Step 3: implement `src/cli.py`** — `argparse` แบบ subcommand `transfer` (`--idss`, `--vp`, `--steps` default 41, `--out` default `outputs/transfer_curve.png`) และ `qpoint` (`--idss`, `--vp`, `--vdd`, `--rd`, `--rs`); จับ `InputError` แล้วพิมพ์ `ERROR: ...` ที่ stderr คืน `2`; `transfer` พิมพ์ตาราง `VGS (V) | ID (mA)` จำนวนจุดที่สุ่มมา 5 จุด + path ของ PNG; `qpoint` พิมพ์ `IDQ`, `VGSQ`, `VDSQ`, `VDS min for saturation (VGS - VP)`, `Region`, `Status` พร้อมหน่วย แล้วคืน `0` ถ้า `valid` และ `3` ถ้าไม่

- [ ] **Step 4: implement `src/verify_cases.py`** — รัน J1–J6 ตาม `docs/validation.md` (J1 `VGS=0` → `IDSS`; J2 `VGS=VP` → 0; J3 `VGS=-2` → 2.000 mA; J4 self-bias 15 V; J5 self-bias 6 V ต้องมี WARNING; J6 `VP=+4` และ `VGS=+1` ต้อง error) พิมพ์ตาราง `Case | Input | Expected | Observed | PASS/FAIL` และ exit code 1 ถ้ามี FAIL

- [ ] **Step 5: รันเทสต์และสคริปต์**

Run: `python -m unittest tests.test_cli -v`
Expected: 4 tests OK

Run: `python -m src.verify_cases`
Expected: 6 แถว ทุกแถว PASS, exit code 0

- [ ] **Step 6: Commit**

```bash
git add src/cli.py src/verify_cases.py tests/test_cli.py
git commit -m "feat: add CLI and J1-J6 verification script"
```

---

### Task 6: เอกสาร สรุปผลรันจริง และส่ง GitHub

**Files:**
- Modify: `README.md`, `docs/ideas.md`
- Create: `docs/validation.md`, `outputs/transfer_curve.png`

**Interfaces:**
- Consumes: ผลรันจริงจาก `python -m src.verify_cases` และ `python -m src.cli`
- Produces: หลักฐาน `docs/validation.md` และ repo บน GitHub พร้อม commit SHA

- [ ] **Step 1: รันคำสั่งจริงและเก็บ output**

Run: `python -m src.cli transfer --idss 8 --vp -4 --steps 41 --out outputs/transfer_curve.png`
Run: `python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1`
Run: `python -m src.cli qpoint --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1`
Run: `python -m src.verify_cases`
Expected: ได้ PNG, ได้ตาราง Q-point 2 ชุด (ชุดที่สองมี WARNING), ตาราง 6 แถว PASS

- [ ] **Step 2: เขียน `docs/validation.md`** เป็นตาราง `Input | Expected | Observed | PASS/FAIL` อย่างน้อย 4 แถว (J1, J3, J4, J5) พร้อมการแทนค่าด้วยมือ 1 กรณี transfer (J3: `8(1 - (-2)/-4)² = 2 mA`) และ 1 กรณี self-bias (J4: bisection หา `ID=2 mA`, `VGS=-2 V`, `VDS=9 V`, `9 ≥ 2` → Saturation) และอธิบายเหตุผลที่ root นี้เป็น physical root

- [ ] **Step 3: อัปเดต `README.md`** ให้มี commands, ตัวอย่าง output จริง, โครงสร้างไฟล์, ขอบเขต และลิงก์ `docs/`

- [ ] **Step 4: รันเทสต์ทั้งหมดอีกครั้งและ commit**

Run: `python -m unittest discover -v`
Expected: ทั้งหมด OK

```bash
git add -A
git commit -m "docs: add validation evidence, README usage and transfer curve"
```

- [ ] **Step 5: สร้าง GitHub repo และ push**

```bash
gh repo create jfet-analyzer --public --source . --remote origin --push
git rev-parse HEAD
```

Expected: URL `https://github.com/phaewaphapoksanthia24-dot/jfet-analyzer` เปิดได้ และได้ SHA 40 ตัว
