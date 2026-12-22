# Lab 06 — FET Bias & Q-Point Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ต่อยอด `jfet-analyzer` (Lab 05 CLI) เป็น Web App ที่วิเคราะห์ Q-point ของ FET 3 ตระกูลครบ 9 กรณี EE01–EE09 พร้อมกราฟ SVG, schematic, tests และหลักฐานตรวจสอบ แล้ว push ขึ้น GitHub

**Architecture:** เพิ่ม core module กลาง (`fet_core.py`, `bias_cases.py`) แยกจาก Flask web layer (`web.py`) และ SVG renderers (`charts.py`, `schematics.py`) โดยคง CLI Lab 05 เดิมทั้งหมด ใช้ Flask server-rendered HTML + inline SVG ไม่มี JavaScript

**Tech Stack:** Python 3.10+, Flask 3.1, unittest, SVG (stdlib), matplotlib เดิม, git

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-qpoint-web-design.md`

## Global Constraints

- Units: V, kΩ, mA, K (mA/V²); แสดงหน่วยทุกค่าที่ผู้ใช้เห็น
- N-channel FET เท่านั้น: `jfet`, `dmosfet`, `emosfet`
- JFET: `IDSS > 0`, `VP < 0`, `VGS <= 0`; d-MOSFET: `IDSS > 0`, `VP < 0`, VGS positive allowed; e-MOSFET: `VT > 0`, `K > 0`
- `VDD > 0`, `RD >= 0`, `RD + RS > 0`; self-bias `RS > 0`; divider `R1 > 0, R2 > 0, RS >= 0`; feedback `RD > 0`, `RG > 0`
- finite inputs only; NaN/inf/ข้อความว่าง -> `InputError` -> HTTP 400 error page ไม่มีกราฟ/ผล/Success
- `MODEL_VALID` แสดงเฉพาะเมื่อ `status == "SATURATION"` เท่านั้น
- ห้าม hard-code Q-point/กราฟ: ทุกค่าอ้างอิง input ปัจจุบัน
- ไม่แตะ/ไม่ stage `outputs/transfer_curve.png` ที่ผู้ใช้แก้ค้างอยู่
- คง CLI Lab 05 และ tests เดิมทั้งหมด (33 tests) ให้ผ่าน

## Review Focus

1. **Invalid input ต้องไม่มีกราฟ/ผลค้าง** — POST `/analyze` ด้วย `K=0`, `VP=+4`, `RS=0` (self), `NaN` ต้องได้ 400 และหน้า error ไม่มี `<svg`, `MODEL_VALID`, ตัวเลข Q-point (test ใน Task 5)
2. **Cutoff/Triode ต้องไม่ถูกประกาศว่า valid** — EE07 `VG=1 < VT=2` เป็น CUTOFF; EE02 `VDD=6` เป็น TRIODE; ต้องมี warning badge และไม่มี `MODEL_VALID` (tests ใน Task 2 และ 5)
3. **JFET VGS > 0 ต้องถูกปฏิเสธ แต่ d-MOSFET VGS > 0 ต้องผ่าน** — EE01 `VG=+1` -> InputError; EE04 `VG=+1` -> 12.5 mA SATURATION (test ใน Task 2)
4. **Physical root / multiple roots** — EE08 divider มีสองราก (2 mA และ 18 mA) ต้องเลือก 2 mA; EE09 feedback มีสองราก (4 mA และ 6.25 mA) ต้องเลือก 4 mA; EE03 `VG=3 V` แต่ `VGSQ≈-1.127 V` (test ใน Task 2)
5. **Graph/Q consistency และ graph เปลี่ยนตาม input** — SVG Q marker ต้อง map กับ `data-plot-*` ตรงกับ result; เปลี่ยน `RS`/`VT` แล้วทั้งค่าและพิกัด SVG เปลี่ยน และ Transfer กับ Load Line ต้องเป็น SVG แยกกัน (tests ใน Task 3 และ Task 5)

---

### Task 1: Core FET device models (`fet_core.py`)

**Files:**
- Create: `src/fet_core.py`
- Test: `tests/test_fet_core.py`

**Interfaces:**
- Produces:
  - `FAMILIES = {"jfet", "dmosfet", "emosfet"}`
  - `validate_device_params(family: str, params: dict) -> None`
  - `device_current(family: str, vgs_v: float, params: dict) -> float` (mA; piecewise cutoff; JFET `vgs_v > 0` raises `InputError`)
  - `curve_points(family: str, params: dict, vgs_min_v: float, vgs_max_v: float, steps: int = 101) -> list[tuple[float, float]]`
- `params` keys: `idss`, `vp` (mA, V) สำหรับ `jfet`/`dmosfet`; `vt`, `k` (V, mA/V²) สำหรับ `emosfet`

- [ ] **Step 1: Write failing tests** ใน `tests/test_fet_core.py`
  - `device_current("jfet", -2, {"idss":8,"vp":-4}) == 2.0`; `vgs=0 -> 8`; `vgs=-4/-5 -> 0`; `vgs=1 -> InputError`
  - `device_current("dmosfet", 1, {"idss":8,"vp":-4}) == 12.5`; `-4 -> 0`
  - `device_current("emosfet", 2, {"vt":2,"k":1}) == 0`; `vgs=4 -> 4`; `vgs=3 -> 1`
  - invalid: family ไม่รู้จัก, `idss<=0`, `vp>=0`, `vt<=0`, `k<=0`, NaN/inf inputs -> `InputError`
  - `curve_points` คืน `steps+1` จุด, endpoints ถูกต้อง, monotonic non-decreasing
- [ ] **Step 2: Run `python -m unittest tests.test_fet_core -v`** -> FAIL (module missing)
- [ ] **Step 3: Implement `src/fet_core.py`** ตาม equations ใน spec (JFET/dMOSFET Shockley, eMOSFET square-law, finite checks)
- [ ] **Step 4: Run test** -> PASS
- [ ] **Step 5: Commit** `git add src/fet_core.py tests/test_fet_core.py && git commit -m "feat: add shared FET device models"`

### Task 2: 9 bias cases, solver and verification script (`bias_cases.py`, `verify_ee_cases.py`)

**Files:**
- Create: `src/bias_cases.py`, `src/verify_ee_cases.py`
- Test: `tests/test_bias_cases.py`

**Interfaces:**
- Produces:
  - `CASE_ORDER: list[str]` = `["EE01", ..., "EE09"]`
  - `CASES: dict[str, dict]` metadata keys: `case_id`, `family`, `family_label` (`N-channel JFET`/`N-channel d-MOSFET`/`N-channel e-MOSFET`), `bias` (`fixed`/`self`/`divider`/`feedback`), `bias_label`, `title`, `inputs` (ordered field keys), `defaults` (dict floats), `notes`
  - `INPUT_SPECS: dict[str, dict]` keys `label`, `unit`, `help` (หน่วยชัดเจน)
  - `analyze(case_id: str, raw_inputs: dict) -> dict` (raises `InputError` สำหรับ invalid)
  - result keys: `case_id, family, family_label, bias, bias_label, title, inputs, idq_ma, vgsq_v, vdsq_v, vg_v, vs_v, vd_v, vds_min_sat_v, region, status, valid, model_valid, messages, steps`
  - `steps`: list ของ dict `{"name","formula","substitution","result"}`
  - `status`: `"SATURATION"` / `"CUTOFF"` / `"TRIODE"`
- Input field keys: `vdd, rd, rs, r1, r2, idss, vp, vg, vt, k, rg`
- Defaults ตาม spec:
  - EE01 `{vdd:15, rd:2, idss:8, vp:-4, vg:-2}`
  - EE02 `{vdd:15, rd:2, rs:1, idss:8, vp:-4}`
  - EE03 `{vdd:15, rd:1, rs:1, r1:400, r2:100, idss:8, vp:-4}`
  - EE04 `{vdd:15, rd:0.5, idss:8, vp:-4, vg:1}`
  - EE05 `{vdd:15, rd:2, rs:1, idss:8, vp:-4}`
  - EE06 `{vdd:15, rd:0.5, rs:0.2, r1:400, r2:100, idss:8, vp:-4}`
  - EE07 `{vdd:15, rd:2, vt:2, k:1, vg:4}`
  - EE08 `{vdd:15, rd:2, rs:0.5, r1:200, r2:100, vt:2, k:0.5}`
  - EE09 `{vdd:12, rd:2, vt:2, k:1, rg:10000}`
- Solver: bisection เหมือน Lab 05 กับ piecewise device current (JFET extension дляหา bracket clamp VGS>=0 -> IDSS แล้วตรวจ VGS<=0 หลัง solve) bracket `[0, upper]`, `upper = device_current_at_zero + 1.0` (finite), 200 iterations / tol 1e-12; fixed bias คำนวณตรง
- Region: `idq <= 1e-9` -> CUTOFF (`model_valid=False`, message "WARNING: ..."); `vdsq >= vgsq - vp` (Shockley) or `vdsq >= vgsq - vt` (eMOSFET) -> SATURATION (`model_valid=True`, messages `[]`); otherwise TRIODE (`model_valid=False`, message "WARNING: VDS ... < ...")
- JFET fixed/any: final `vgsq > 1e-9` -> `InputError`; cutoff at VG <= VP is CUTOFF not InputError
- `rg` EE09: validate finite > 0, ignore in Q calculation; note in steps/messages (`IG≈0`) and result inputs preserved
- Validation ตาม Global Constraints; `raw_inputs` รับได้ทั้ง str/float; missing/empty -> InputError; unknown extra keys ignored
- `verify_ee_cases.py`: รัน EE01–EE09 defaults + sensitivity + model limits พิมพ์ตาราง `CASE | ... | RESULT`, จบ `N/N cases passed`, exit 0/1

- [ ] **Step 1: Write failing tests** `tests/test_bias_cases.py`
  - EE01: idq 2, vgsq -2, vdsq 11, vg -2, vs 0, vd 13? (VDD 15 - ID*RD=15-4=11; wait node: VD=15-4=11 equals VDS since VS=0; VG=-2; VS=0; VDS=11) check status SATURATION/model_valid
  - EE02: 2, -2, 9, VG=0, VS=2, VD=11, SATURATION
  - EE03: idq≈4.127, vgs≈-1.127, vds≈6.746, VG=3, SATURATION
  - EE04: 12.5, 1, 8.75, VG=1, SATURATION (dMOSFET positive VGS)
  - EE05: 2, -2, 9, SATURATION
  - EE06: idq≈11.266, vgs≈0.747, vds≈7.114, VG=3, SATURATION
  - EE07: 4, 4, 7, SATURATION
  - EE08: 2, 4, 10, VG=5, SATURATION (not 18 mA root)
  - EE09: 4, 4, 4, VG=VD=VGS=4, SATURATION (not 6.25 mA root)
  - EE02 VDD=6 -> status TRIODE, model_valid False, "WARNING" in messages
  - EE07 VG=1 -> status CUTOFF, idq≈0, model_valid False, warning
  - EE01 VG=1 -> InputError; EE04 VG=1 okay
  - invalid: VDD<=0, VP>=0, IDSS<=0, K<=0, VT<=0, self RS<=0, divider R1<=0/R2<=0, RD+RS<=0, feedback RD<=0, RG<=0, NaN/inf/empty strings -> InputError
  - EE09 changing RG 10000 -> 100 Q unchanged (ideal DC)
  - Sensitivity: EE02 RS 1 -> 1.5: IDQ decreases (compute expected 8(1-1.5ID/4)^2 solve or assert less and Shockley/VGS equation hold); EE07 VG 4->3: IDQ 4->1; EE07 VT 2->3: IDQ 4->1; EE02 VDD 15->12: IDQ same 2, VDSQ 9->6
  - `CASE_ORDER` and `CASES` ครอบคลุม EE01–EE09 ครบ metadata family/bias
- [ ] **Step 2: Run `python -m unittest tests.test_bias_cases -v`** -> FAIL
- [ ] **Step 3: Implement `src/bias_cases.py` + `src/verify_ee_cases.py`**
- [ ] **Step 4: Run tests + `python -m src.verify_ee_cases`** -> PASS ทุกกรณี
- [ ] **Step 5: Commit** `git add src/bias_cases.py src/verify_ee_cases.py tests/test_bias_cases.py && git commit -m "feat: solve EE01-EE09 FET bias cases"`

### Task 3: SVG engineering graphs (`charts.py`)

**Files:**
- Create: `src/charts.py`
- Test: `tests/test_charts.py`

**Interfaces:**
- Produces:
  - `render_transfer_bias_svg(result: dict) -> str`
  - `render_load_line_svg(result: dict) -> str`
  - Both return complete `<svg ...>...</svg>` strings; SVG attributes include:
    - `data-role="transfer-bias-chart"` / `data-role="load-line-chart"`
    - plot mapping: `data-xmin`, `data-xmax`, `data-ymin`, `data-ymax`, `data-plot-left`, `data-plot-right`, `data-plot-top`, `data-plot-bottom`
    - Transfer: path `data-role="transfer-curve"`, bias line `data-role="bias-line"` with `data-formula` (e.g. `"VGS=VG"`, `"VGS=-ID*RS"`, `"VGS=VG-ID*RS"`, `"VGS=VDD-ID*RD"`)
    - Q marker: circle `data-role="qpoint"` with `data-q-vgs`, `data-q-id` (SATURATION/TRIODE)
    - CUTOFF: circle `data-role="cutoff-point"` with `data-q-vgs`, `data-q-id="0"` (no `data-role="qpoint"`)
    - Load line: path/line `data-role="load-line"` with `data-intercept-vds` (VDD), `data-intercept-id` (VDD/(RD+RS)), Q `data-role="qpoint"` `data-q-vds`, `data-q-id` (or cutoff-point)
    - visible axis labels `VGS (V)`, `ID (mA)`, `VDS (V)`
    - warning/status annotation when `not model_valid` (e.g. `WARNING`, `CUTOFF`, `TRIODE`)
- Coordinate mapping: `px = left + (v - xmin)/(xmax-xmin)*(right-left)`; `py = bottom - (i - ymin)/(ymax-ymin)*(bottom-top)` (ymin=0)
- Graph A: Transfer curve ตาม family/params (JFET VP..0; dMOSFET VP..max(0, VGSQ+1); eMOSFET 0..max(VT+2, VGSQ+1)); Bias line ตาม bias relation clipped กับ plot box; Q marker/drop lines; legend.
- Graph B: Drain Load Line ผ่าน `(0, VDD/(RD+RS))` และ `(VDD, 0)`; x range `0..max(VDD,VDSQ)*1.05`, y range `0..max(load_intercept, IDQ)*1.15`; Q marker/drop lines.
- ห้ามใช้ Shockley กับ Drain Load Line ในกราฟเดียวกัน; สองกราฟแยก SVG

- [ ] **Step 1: Write failing tests** `tests/test_charts.py`
  - EE02 default: transfer SVG มี `VGS (V)`, `ID (mA)`, `data-role="transfer-curve"`, `data-role="bias-line"`, `data-formula="VGS=-ID*RS"`, qpoint attrs vgs=-2/id=2; load SVG มี `VDS (V)`, `data-role="load-line"`, intercept-vds=15, intercept-id=5 (15/(2+1)), qpoint attrs vds=9/id=2
  - marker cx/cy ตรงกับ mapping data (`data-plot-*` + xmin/xmax/ymax) ภายใน 0.5 px
  - EE07 (emosfet): transfer curve square-law, bias formula `VGS=VG`, Q 4mA/4V; EE09 feedback: bias formula `VGS=VDD-ID*RD`, Q vds=4/id=4; EE04 dMOSFET positive: chart contains Q vgs=1/id=12.5
  - EE07 VG=1 CUTOFF: SVG has `CUTOFF`, `data-role="cutoff-point"`, no `data-role="qpoint"`, and no `MODEL_VALID`
  - EE02 VDD=6 TRIODE: SVG has `TRIODE`/`WARNING`, qpoint present from result, no `MODEL_VALID`
  - Separate SVGs: transfer svg does not contain `VDS (V)`; load svg does not contain `VGS (V)`
  - Change RS -> bias-line/q coordinates change; change VT -> curve/Q change
- [ ] **Step 2: Run `python -m unittest tests.test_charts -v`** -> FAIL
- [ ] **Step 3: Implement `src/charts.py`** (pure stdlib, `html.escape`; helper `_map`/`_nice_ticks`/Liang-Barsky clipping)
- [ ] **Step 4: Run tests** -> PASS
- [ ] **Step 5: Commit** `git add src/charts.py tests/test_charts.py && git commit -m "feat: add SVG transfer and drain load line charts"`

### Task 4: SVG schematics (`schematics.py`)

**Files:**
- Create: `src/schematics.py`
- Test: `tests/test_schematics.py`

**Interfaces:**
- Produces: `render_schematic(result: dict) -> str` คืน `<svg ...>` ที่มี:
  - root `<g data-role="schematic" data-family="{family}" data-bias="{bias}">` (หรือ attributes บน `<svg>` โดยตรง)
  - device symbol group `data-role="device" data-family="{family}"`:
    - JFET: `data-feature="jfet-gate-arrow"`
    - dMOSFET: `data-feature="insulated-gate"`, `data-feature="continuous-channel"`
    - eMOSFET: `data-feature="insulated-gate"`, `data-feature="broken-channel"`
  - components ตาม bias: Fixed (`data-component="RD"`, `data-component="VG"`), Self (`RD`, `RS`, `RG` labeled `IG≈0`), Divider (`R1`, `R2`, `RD`, `RS`), Feedback (`RD`, `RG` between drain and gate labeled `IG≈0`)
  - label ค่าจาก `result["inputs"]` และชื่อ component ชัดเจน (`RD = 2 kΩ` ฯลฯ); ห้ามมี component ที่ไม่ตรงกับ bias (เช่น fixed ต้องไม่มี R1/R2)
- [ ] **Step 1: Write failing tests** `tests/test_schematics.py`
  - EE01/EE02/EE03/EE04/EE06/EE07/EE08/EE09 ตามลำดับ: ตรวจ `data-family`, `data-bias`, `data-component` ครบ/ไม่เกิน และค่าตัวเลขตรง input
  - JFET has `jfet-gate-arrow`; dMOSFET has `insulated-gate` + `continuous-channel` and not `broken-channel`; eMOSFET has `insulated-gate` + `broken-channel` and not `continuous-channel`
  - divider EE03 has R1=400, R2=100; feedback EE09 has `RG` label and drain-gate connection marker `data-connection="drain-gate"`
  - self-bias has `RG` to ground label `IG≈0`
- [ ] **Step 2: Run `python -m unittest tests.test_schematics -v`** -> FAIL
- [ ] **Step 3: Implement `src/schematics.py`** (SVG shapes with rails, device symbols, resistor boxes, labels escaped)
- [ ] **Step 4: Run tests** -> PASS
- [ ] **Step 5: Commit** `git add src/schematics.py tests/test_schematics.py && git commit -m "feat: add device and bias schematic SVGs"`

### Task 5: Flask web app, templates, CSS, entry point

**Files:**
- Create: `src/web.py`, `run_web.py`, `templates/base.html`, `templates/index.html`, `templates/error.html`, `static/style.css`
- Modify: `requirements.txt` (add `flask>=3.1`), `.gitignore` (add maybe `instance/`? optional)
- Test: `tests/test_web.py`

**Interfaces:**
- Produces:
  - `create_app() -> flask.Flask`; routes:
    - `GET /` (optional `?case=EE01..EE09`; default `EE02`; ถ้า case ไม่รู้จัก -> 400 error page) render index พร้อมผลจาก defaults ของ case นั้น
    - `POST /analyze` form fields: `case`, fields ตาม `CASES[case]["inputs"]`; สำเร็จ -> 200 index; `InputError` -> 400 error.html
    - `GET /health` -> JSON `{"status":"ok"}`
  - Template filter/helper `fmt(value)`; template contexts: `cases`, `case`, `result`, `transfer_svg`, `load_svg`, `schematic_svg`, `error`, `form_values`
- `run_web.py`: `app = create_app()`; `if __name__ == "__main__": app.run(host="127.0.0.1", port=int(os.environ.get("PORT","5000")), debug=False)`
- `index.html`:
  - case selector form GET `/` `select name="case"` ครบ EE01–EE09 (option text มี family + bias) + ปุ่ม load; quick links/labels ครบ 9 กรณี
  - analyze form POST `/analyze` มี hidden `case` และ input fields ของ case ปัจจุบัน (`name` ตรง field keys, units labels, values จาก `form_values`)
  - result section (ถ้ามี `result`):
    - badge: if `result.model_valid` text `MODEL_VALID · SATURATION`; else text `WARNING · {status}` (ไม่มีคำSuccess)
    - Q cards `IDQ (mA)`, `VGSQ (V)`, `VDSQ (V)`; nodes `VG (V)`, `VS (V)`, `VD (V)`; device/bias labels
    - steps table/list ทุก steps
    - warnings messages
    - `{{ transfer_svg|safe }}`, `{{ load_svg|safe }}`, `{{ schematic_svg|safe }}`
    - RG ideal-DC note
  - explanatory sections: วิธีใช้, EE01–EE09 coverage, Model limits
- `error.html`: แสดง error message, ลิงก์กลับหน้า `/case`; **ห้ามมี `<svg`, ห้ามมี `MODEL_VALID`/Success/ตัวเลข Q-point**
- CSS: responsive simple clean, ฟอร์ม/การ์ด/ตาราง/badge, กราฟขาว-สะอาด, ไม่ใช้ JS

- [ ] **Step 1: Write failing tests** `tests/test_web.py` (ใช้ `app.test_client()`)
  - GET `/` 200; มี `select name="case"`, options EE01–EE09, form action `/analyze`, labels units
  - GET `/?case=EE01`..`EE09` 200; each page has expected default Q numbers (e.g. EE07 contains 4.000 or 4; EE09 contains 4) and `MODEL_VALID`
  - POST `/analyze` with each case defaults: 200, `MODEL_VALID`, expected value presence for EE02 (2.000, -2.000, 9.000), EE03 (4.127 etc), EE04 (12.500), EE06 (11.266), EE07 (4.000), EE08 (2.000), EE09 (4.000)
  - POST `/analyze` EE02 with `rs=1.5`: 200 and output differs from rs=1 (e.g., `IDQ` not 2.000) — verify sensitivity via web
  - POST `/analyze` EE07 with `vg=1`: 200, contains `CUTOFF`, contains `WARNING`, not `MODEL_VALID`
  - POST `/analyze` EE02 with `vdd=6`: 200, contains `TRIODE`, not `MODEL_VALID`
  - invalid: POST EE02 `vp=4`, EE07 `k=0`, EE08 `r1=0`, EE02 `rs=0`, EE09 `rg=0`, non-numeric `vdd=abc`, empty -> 400; body has `<svg` absent and `MODEL_VALID` absent; error message present
  - HTML escaping: invalid case/input with `<script>` not reflected raw; status 400
  - GET `/health` 200 JSON `{"status":"ok"}`
  - existing tests + new tests both pass (`python -m unittest discover -v`)
- [ ] **Step 2: Run `python -m unittest tests.test_web -v`** -> FAIL
- [ ] **Step 3: Implement files** (`src/web.py`, templates, CSS, `run_web.py`, update `requirements.txt`)
- [ ] **Step 4: Run `python -m unittest discover -v`** -> PASS ทั้งหมด (Lab 05 เดิม + ใหม่)
- [ ] **Step 5: Commit** `git add src/web.py run_web.py templates static requirements.txt tests/test_web.py && git commit -m "feat: add Flask web UI for FET Q-point analysis"`

### Task 6: Validation evidence, README update, real-run checks

**Files:**
- Modify: `README.md`, `docs/validation.md`
- Maybe add screenshot/artifacts? optional; do not commit generated temp files
- Create/modify: none in src unless bug found (if bug found, add test first)

**Interfaces:**
- `README.md` sections: Lab 06 overview, features EE01–EE09, install (`pip install -r requirements.txt`), run `python run_web.py` -> http://127.0.0.1:5000, routes, tests `python -m unittest discover -v`, `python -m src.verify_ee_cases`, structure including new modules, note Lab 05 CLI commands still work.
- `docs/validation.md` add clear Lab 06 section:
  - Commands actually run + observed output summaries (test count, verify_ee_cases output)
  - Table EE01–EE09 actual output values vs hand/reference + PASS/FAIL
  - Hand calculations ≥3 examples across families: EE02 (JFET self), EE04 or EE06 (dMOSFET), EE07 or EE09 (eMOSFET) with equation substitution & physical root explanation
  - Sensitivity evidence: actual before/after values and direction (EE02 RS 1→1.5, EE07 VG 4→3, EE07 VT 2→3 or similar)
  - Model limits evidence: EE02 VDD=6 TRIODE warning; EE07 VG=1 CUTOFF; EE01 VG=1 invalid 400
  - Graph evidence: describe SVG elements/Q coords and note how checked; if browser used, actual browser + URLs/screenshots; if Playwright MCP not run state `Playwright MCP: NOT RUN` and name actual browser/client used truthfully (e.g., `Flask test client`, or actual browser if used)
- [ ] **Step 1: Run full verification** (`python -m unittest discover -v`, `python -m src.verify_ee_cases`) capture real output
- [ ] **Step 2: Start Flask server** (`python run_web.py` background or via shell; wait/health check) and fetch pages with HTTP client (`Invoke-WebRequest`/curl) to verify real serving, all cases, invalid input 400; optionally use browser tool if available and record honestly
- [ ] **Step 3: Update README.md + docs/validation.md** with actual observed results only (ห้ามแต่ง output)
- [ ] **Step 4: Run tests again** -> PASS; verify `git status` has no unintended artifacts and `outputs/transfer_curve.png` remains unstaged/user change
- [ ] **Step 5: Commit** `git add README.md docs/validation.md && git commit -m "docs: add Lab 06 usage and validation evidence"` (include design/plan docs if not yet committed: `docs/superpowers/...`)

### Task 7: Final verification and push to GitHub

**Files:** none (verification/git only)

- [ ] **Step 1: Run all checks**: `python -m unittest discover -v` (all tests pass), `python -m src.verify_ee_cases` (all pass), `python -m src.cli qpoint --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1` (Lab 05 still works)
- [ ] **Step 2: Check git diff/status**: ensure only intended files staged/committed; `outputs/transfer_curve.png` user change left unstaged untouched
- [ ] **Step 3: Push** `git push origin main`; verify with `git status --short --branch` and `git log --oneline -n 5`; confirm remote HEAD matches local
- [ ] **Step 4: Report** commit hash, pushed URL, test summary, verify summary, any limitations/browser evidence honesty

---

## Self-Review Notes

- Spec coverage: ครบ goals (3 families, 9 cases, Q-point, nodes, status, equations, graphs, schematic, sensitivity, tests, docs, push), constraints, ER-01..ER-06
- Type consistency: `result` keys ใช้ร่วมกันระหว่าง `bias_cases`, `charts`, `schematics`, `web`; input keys ตรง `INPUT_SPECS`/`CASES`
- Review Focus ทั้ง 5 ครอบคลุมด้วย tests ใน Task 2/3/5
- Builder call: validation เพิ่ม `RD + RS > 0` เพื่อให้ Drain Load Line มีนิยาม; `RG > 0` สำหรับ EE09; `chart` ใช้ `result["inputs"]` และ `CASE` params
