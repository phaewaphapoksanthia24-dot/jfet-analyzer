# Lab 06 — FET Bias & Q-Point Analyzer Web Design

> ENG29 2121 · Lab 06 · ต่อยอดจาก `jfet-analyzer` (Lab 05)
> รูปแบบ: Python + Flask server-rendered HTML + inline SVG (ไม่ใช้ JavaScript)

## 1. Intent and Why

Lab 06 ต่อยอดจากโปรเจกต์ Lab 05 (N-channel JFET self-bias CLI) ให้เป็น
Web App ที่ใช้ศึกษาจุดทำงาน DC ของ FET ทั้งสามตระกูล (JFET, d-MOSFET,
e-MOSFET) ผ่านวงจรไบอัส 9 กรณี (EE01–EE09) โดยผู้เรียนเห็นทั้งสมการ
จุดตัดบน Transfer Curve, ตำแหน่ง Q บน Drain Load Line และสถานะว่า
แบบจำลองใช้ได้จริงหรือไม่

ผู้ใช้หลัก: นักศึกษา Electrical Engineering ที่ต้องส่ง Lab 06 และอธิบายผล
ทางอิเล็กทรอนิกส์ได้ ไม่ใช่แค่เห็นตัวเลข

## 2. Goals / Non-goals / Anti-goals

### Goals
- คำนวณ Q-point `I_DQ`, `V_GSQ`, `V_DSQ`, node voltages (`V_G`, `V_S`, `V_D`)
  ของ N-channel FET 3 ตระกูล ใน 9 กรณี EE01–EE09
- แสดงสมการ device + bias line + การแทนค่า + operating status
- แสดงกราฟ: (A) Transfer Characteristic × Bias Line พร้อมจุดตัด Q
  (B) DC Drain Load Line พร้อม Q
- แสดง schematic SVG ที่แยกสัญลักษณ์ JFET / d-MOSFET / e-MOSFET และ
  ต่อสายตรงกับวงจรที่เลือก
- ปรับพารามิเตอร์ผ่านฟอร์มแล้วผลและกราฟเปลี่ยนตาม input ปัจจุบัน (ER-01)
- ตรวจ Operating Region และรายงาน Cutoff/Triode/Invalid อย่างซื่อสัตย์ (ER-02)
- คง CLI Lab 05 และ tests เดิมให้ทำงานได้ ไม่ทำ breaking change
- มีหลักฐานตรวจสอบ EE01–EE09, hand-check, sensitivity, model limits,
  graph evidence, tests และ README วิธีรัน

### Non-goals
- AC analysis, small-signal, SPICE/ngspice co-simulation
- P-channel, BJT
- ระบบ login, ฐานข้อมูล, persistence ของค่าที่ผู้ใช้กรอก
- JavaScript framework / SPA / build tooling
- ออกแบบค่าองค์ประกอบอัตโนมัติ (synthesis)

### Anti-goals (failure conditions)
- Hard-code Q-point หรือกราฟที่ไม่อ้างอิง input ปัจจุบัน
- แสดง Success/`MODEL_VALID` ทั้งที่ Region ไม่ผ่านหรือ Cutoff
- แสดงกราฟ/Success ขณะ input invalid
- ใช้ Shockley กับ e-MOSFET หรือใช้ Bias Line ผิดสมการ
- วาด Shockley ตัดกับ Drain Load Line บนแกนเดียวกัน

## 3. Constraints
- ต่อยอด repo `jfet-analyzer` เดิม (Python 3.10+, matplotlib เดิม)
- เพิ่ม Flask (ติดตั้งอยู่แล้วใน environment: Flask 3.1.3) ใน requirements
- หน่วยทั้งระบบ: V, kΩ, mA, K (mA/V²)
- ต้อง push ขึ้น `main` ของ `https://github.com/phaewaphapoksanthia24-dot/jfet-analyzer.git`
- หลักฐาน browser ต้องบันทึกตามจริง (ถ้าไม่ได้ใช้ Playwright MCP ให้ระบุ NOT RUN และชื่อ browser ที่ใช้จริง หรือระบุว่าใช้ Flask test client/HTTP เท่านั้น)

## 4. Approaches Considered
1. **Flask + server-rendered HTML + inline SVG (เลือกแล้ว)**
   - ข้อดี: ต่อยอด Python เดิม, ทดสอบฟอร์ม/ผลด้วย Flask test client ได้,
     ตรวจพิกัดกราฟใน SVG ได้, ไม่ต้องใช้ JS, แสดงผล offline ได้
   - ข้อเสีย: ต้องเขียน SVG renderer เอง (แต่ควบคุมได้)
2. Python stdlib `http.server` + SVG
   - ข้อดี: ไม่เพิ่ม dependency
   - ข้อเสีย: routing/parsing ฟอร์ม verbose และเสี่ยง bug มากกว่า
3. Flask + matplotlib PNG
   - ข้อดี: ใช้ plot เดิมบางส่วน
   - ข้อเสีย: ตรวจ geometry ของกราฟยาก, หน้าเว็บต้อง serve รูปแยก,

## 5. Architecture

```
jfet-analyzer/
├── src/
│   ├── errors.py             # InputError (เดิม)
│   ├── jfet_model.py         # Shockley เดิม (คงไว้)
│   ├── self_bias.py          # self-bias เดิม (คงไว้)
│   ├── cli.py, verify_cases.py  # Lab 05 เดิม (คงไว้)
│   ├── fet_core.py           # ใหม่: device models 3 ตระกูล + validation
│   ├── bias_cases.py         # ใหม่: 9 กรณี EE01–EE09, defaults, solver, region
│   ├── schematics.py         # ใหม่: inline SVG schematic ตาม device+bias
│   ├── charts.py             # ใหม่: inline SVG transfer+bias และ drain load line
│   ├── web.py                # ใหม่: Flask app factory, routes, form parsing
│   └── verify_ee_cases.py    # ใหม่: ตรวจ EE01–EE09 + sensitivity + model limits
├── templates/
│   ├── base.html
│   ├── index.html            # ฟอร์ม + ผล + กราฟ + schematic + หลักฐาน/info
│   └── error.html            # input invalid (ไม่มีกราฟ/Success)
├── static/style.css
├── tests/
│   ├── test_fet_core.py      # ใหม่
│   ├── test_bias_cases.py    # ใหม่ EE01–EE09 + sensitivity + region
│   ├── test_charts.py        # ใหม่ graph geometry/units
│   ├── test_schematics.py    # ใหม่ device/bias symbols
│   ├── test_web.py           # ใหม่ routes/form/error/no-hardcode
│   └── (tests เดิมคงไว้)
├── docs/
│   ├── design.md, validation.md, ideas.md
│   └── superpowers/specs/2026-12-22-lab06-fet-qpoint-web-design.md
├── run_web.py                # entry point `python run_web.py` -> 127.0.0.1:5000
└── README.md                 # อัปเดตวิธีรัน Lab 05 + Lab 06
```

Module boundaries:
- `fet_core.py`: `transfer_current(family, params, vgs)` + validation
  (`family` in `jfet`, `dmosfet`, `emosfet`), curve sampler. ไม่รู้จัก bias circuit.
- `bias_cases.py`: metadata ของ EE01–EE09 (id, family, bias, label, defaults,
  input fields), `analyze(case_id, inputs)` -> result dict. ทำ validation,
  solve, node voltages, region, status, messages, equation steps.
- `charts.py`: รับ result + curve/bias data -> SVG string และ metadata
  (viewBox, Q pixel coords) ตามสเกลจริง.
- `schematics.py`: รับ family + bias -> SVG string.
- `web.py`: parse/validate form, เรียก `analyze`, render template. ไม่คำนวณฟิสิกส์เอง.
- templates/static: HTML/CSS server-rendered เท่านั้น.

## 6. Physics and 9 Cases

### Device equations
- JFET / d-MOSFET (Shockley): `I_D = I_DSS (1 - V_GS/V_P)^2`
  - `I_DSS > 0`, `V_P < 0`
  - cutoff เมื่อ `V_GS <= V_P` -> `I_D = 0`
  - JFET N-channel: ต้องมี `V_GS <= 0` (V_GS > 0 = Input Invalid, นอกโมเดล)
  - d-MOSFET: อนุญาต `V_GS > 0` ภายใต้ Shockley ( depletion mode)
  - saturation condition: `V_DS >= V_GS - V_P`
- e-MOSFET: `I_D = K (V_GS - V_T)^2` เมื่อ `V_GS > V_T`, `K > 0`, `V_T > 0`
  - cutoff เมื่อ `V_GS <= V_T` -> `I_D = 0`
  - saturation condition: `V_DS >= V_GS - V_T`
- Node voltages:
  - `V_S = I_D * R_S` (RS=0 สำหรับ fixed/feedback)
  - `V_D = V_DD - I_D * R_D`
  - `V_DS = V_D - V_S = V_DD - I_D*(R_D + R_S)`
  - `V_GS = V_G - V_S` ตามวงจร

### Bias relations
| Code | Family | Bias | Relation | Inputs (V, kΩ, mA, mA/V²) |
|---|---|---|---|---|
| EE01 | JFET | Fixed | `V_GS = V_G` | VDD, RD, IDSS, VP, VG (negative) |
| EE02 | JFET | Self | `V_GS = -I_D R_S` | VDD, RD, RS, IDSS, VP |
| EE03 | JFET | Divider | `V_G = VDD R2/(R1+R2)`, `V_GS = V_G - I_D R_S` | VDD, RD, RS, R1, R2, IDSS, VP |
| EE04 | d-MOSFET | Fixed | `V_GS = V_G` | VDD, RD, IDSS, VP, VG |
| EE05 | d-MOSFET | Self | `V_GS = -I_D R_S` | VDD, RD, RS, IDSS, VP |
| EE06 | d-MOSFET | Divider | `V_G = VDD R2/(R1+R2)`, `V_GS = V_G - I_D R_S` | VDD, RD, RS, R1, R2, IDSS, VP |
| EE07 | e-MOSFET | Fixed | `V_GS = V_G` | VDD, RD, VT, K, VG |
| EE08 | e-MOSFET | Divider | `V_G = VDD R2/(R1+R2)`, `V_GS = V_G - I_D R_S` | VDD, RD, RS, R1, R2, VT, K |
| EE09 | e-MOSFET | Drain Feedback | `V_GS = V_D = VDD - I_D R_D` (IG≈0, RG ไม่มีผล DC) | VDD, RD, VT, K |

### Reference defaults (for demo/validation)
- EE01: `VDD=15, RD=2, IDSS=8, VP=-4, VG=-2`
  -> IDQ=2 mA, VGSQ=-2 V, VDSQ=11 V
- EE02: `VDD=15, RD=2, RS=1, IDSS=8, VP=-4`
  -> IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V
- EE03: `VDD=15, RD=1, RS=1, IDSS=8, VP=-4, R1=400, R2=100`
  -> VG=3 V; IDQ≈4.127 mA, VGSQ≈-1.127 V, VDSQ≈6.746 V
- EE04: `VDD=15, RD=0.5, IDSS=8, VP=-4, VG=+1`
  -> IDQ=12.5 mA, VGSQ=1 V, VDSQ=8.75 V
- EE05: `VDD=15, RD=2, RS=1, IDSS=8, VP=-4`
  -> IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V (student-chosen values, same as EE02)
- EE06: `VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=-4, R1=400, R2=100`
  -> VG=3 V; IDQ≈11.266 mA, VGSQ≈0.747 V, VDSQ≈7.114 V
- EE07: `VDD=15, RD=2, VT=2, K=1, VG=+4`
  -> IDQ=4 mA, VGSQ=4 V, VDSQ=7 V
- EE08: `VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100`
  -> VG=5 V; IDQ=2 mA, VGSQ=4 V, VDSQ=10 V
- EE09: `VDD=12, RD=2, VT=2, K=1` (gate to drain via RG)
  -> IDQ=4 mA, VGSQ=4 V, VDSQ=4 V

### Solver
- หา root ของ `g(I_D) = I_D - device_current(V_GS(I_D))` ด้วย bisection
  โดย device current เป็น piecewise (cutoff -> 0) เหมือน Lab 05
- Bracket `[0, upper]`: upper = device current ที่ `I_D=0` (VGS สูงสุดของวงจร)
  + margin หรือ `max(IDSS, ...)`; ตรวจ sign ปลาย bracket; ถ้าไม่เปลี่ยน sign
  และ residual ที่ 0 ไม่≈0 -> `NO_PHYSICAL_ROOT`/InputInvalid
- Fixed bias: `VGS = VG` คำนวณตรงจาก device equation (cutoff ถ้า VG ≤ VT/VP)
- Divider/Feedback ที่ RS=0 หรือ RD=0: แก้ตรงได้หรือ bisection ยังใช้ได้
- Aspiration: ใช้ `transfer_current` piecewise ตรวจ root ทางฟิสิกส์ único
- ทุกค่าตัวเลขต้องมาจาก computation จาก input ปัจจุบัน ห้าม hard-code

### Validation rules
- finite: ทุก input ต้องเป็นจำนวนจริง finite (NaN/inf -> InputError)
- VDD > 0; RD >= 0
- Self-bias: RS > 0
- Divider: R1 > 0, R2 > 0, RS >= 0
- Fixed: VG finite; (JFET: VG <= 0 ณ จุด Q; ถ้า VG > 0 invalid); RS=0
- Feedback: RD > 0
- Shockley: IDSS > 0, VP < 0
- e-MOSFET: VT > 0, K > 0
- JFET: `V_GSQ > 0` -> invalid "Input Invalid: JFET N-channel ต้องมี VGS ≤ 0"
- d-MOSFET: VGS positive allowed
- Lower/upper bounds in form should show units; invalid shows error page (HTTP 400)
  with clear reason and NO charts/Success

### Status semantics (ER-02)
Result fields: `status` (`SATURATION`/`CUTOFF`/`TRIODE`/`INPUT_INVALID`/`NO_PHYSICAL_ROOT`),
`model_valid` bool (only true for SATURATION), `messages` list, `region`,
`idq_ma`, `vgsq_v`, `vdsq_v`, `vg_v`, `vs_v`, `vd_v`, `vds_min_sat_v`.
- SATURATION: model_valid true -> badge "MODEL_VALID · SATURATION"
- CUTOFF: model_valid false -> warning badge "CUTOFF — ไม่มี Q-point ใน saturation",
  still show computed values (`IDQ=0`) and graphs with cutoff note; never "Success"/MODEL_VALID
- TRIODE: model_valid false -> warning "Operating Region ไม่ผ่าน: VDS < VGS−VP/ VT"
  show values + graphs + warning, no success
- Input invalid -> error page, HTTP 400, no computed result/graph
- NO_PHYSICAL_ROOT -> error/warning without fake values

## 7. Web UI

### Routes
- `GET /` -> หน้า analyzer กรณีเริ่มต้น EE02 (หรือ `?case=EE01..EE09` เลือก preset)
- `GET /?case=EE02` -> ฟอร์ม prefilled defaults ของ case นั้น
- `POST /analyze` -> รับ form fields (`case`, input fields), validate, analyze, render results
  - สำเร็จ/คำนวณได้ -> HTTP 200 หน้า index พร้อมผล (warning ถ้าไม่ valid)
  - input invalid -> HTTP 400 error.html (ไม่มีกราฟ/ผล/Success)
- `GET /health` -> JSON `{"status":"ok"}` (optional)
- static `/static/style.css`

### Index page content
- Header: ชื่อ Lab 06, คำอธิบายสั้น
- Preset bar: ลิงก์ EE01–EE09 ครบ 9 ปุ่ม/ลิงก์ (active state)
- ฟอร์ม:
  - เลือก device family + bias method (หรือ case preset) — อย่างน้อยมี `<select name="case">`
    ที่มี EE01–EE09 และ radio/select แสดง device+bias
  - inputs ตามกรณี (เฉพาะที่เกี่ยวข้อง) พร้อมหน่วยและ label ชัดเจน (V, kΩ, mA, mA/V²)
  - ปุ่ม "Analyze"
- ผลลัพธ์ (เฉพาะเมื่อ analyze สำเร็จ):
  - badge สถานะ (SATURATION/MODEL_VALID หรือ WARNING/CUTOFF/TRIODE)
  - การ์ด Q-point: IDQ (mA), VGSQ (V), VDSQ (V)
  - Node voltages: VG, VS, VD
  - Device & Bias Method ที่ใช้
  - สมการและขั้นตอนแทนค่า (device equation + bias relation + node equations)
  - Warning messages (ถ้ามี)
  - กราฟ A: Transfer Curve × Bias Line + Q (SVG)
  - กราฟ B: DC Drain Load Line + Q (SVG)
  - Schematic ของวงจร (SVG) สอดคล้อง device+bias
- ส่วน "หลักฐาน/วิธีใช้" สั้น ๆ อธิบาย 9 กรณีและ model limits
- ทุกผล/label ผูกกับ input ปัจจุบัน (ไม่ cache/mock)

### Graph requirements (SVG)
- แกนมี label+หน่วย: กราฟ A `VGS (V)` แนวนอน, `ID (mA)` แนวตั้ง;
  กราฟ B `VDS (V)` แนวนอน, `ID (mA)` แนวตั้ง
- กราฟ A:
  - Transfer curve ตาม family (Shockley หรือ Square-law) เฉพาะช่วงที่โมเดลใช้ได้
    (JFET: VP..0; d-MOSFET: VP..upper positive ที่เหมาะสม; e-MOSFET: 0..upper, แสดง cutoff ที่ VGS<=VT)
  - Bias line: Fixed = vertical VGS=VG; Self = `ID=-VGS/RS`; Divider = `ID=(VG-VGS)/RS`
    (หรือ vertical ถ้า RS=0); Feedback = `VGS=VDD-ID*RD`
  - Q marker + dashed drop lines ไปแกน; label `Q (VGSQ, IDQ)`
  - ถ้า CUTOFF: แสดงกราฟพร้อม label ชัดว่า cutoff ไม่มี Q marker แบบ conduction
    (หรือ marker ที่ ID=0 ชัดเจน); ไม่แสดง MODEL_VALID
  - ถ้า TRIODE: แสดงกราฟพร้อม warning/region legend ชัด
- กราฟ B:
  - Load line ผ่าน `(0, VDD/(RD+RS))` และ `(VDD, 0)` (ถ้า RD+RS=0? ควร validate อย่างน้อย RD>0? EE cases RD>0; ถ้า RD+RS=0 load line เป็นเส้นตั้ง? จัดการ defensive)
  - Q marker `(VDSQ, IDQ)` + drop lines
  - ใช้หน่วยและสเกลอัตโนมัติจากค่าจริง; clip อย่างเหมาะสม
- SVG ต้องมี data attributes/ids ที่ทดสอบได้ เช่น `data-role="transfer-curve"`,
  `data-role="bias-line"`, `data-role="qpoint"`, `data-q-vgs`, `data-q-id`,
  `data-role="load-line"`, `data-q-vds` เพื่อ compute ตรวจความสอดคล้อง
- ห้ามวาด Shockley ตัดกับ Drain Load Line ในกราฟเดียวกัน

### Schematic requirements
- แยกสัญลักษณ์ device ชัดเจน:
  - JFET: gate junction line + arrow, drain/source
  - d-MOSFET: insulated gate, continuous channel line (depletion)
  - e-MOSFET: insulated gate, broken/segmented channel line (enhancement)
  - N-channel arrow ทิศทางสอดคล้อง
- แสดง component ตาม bias:
  - Fixed: VDD, RD, VGG/VG source (หรือ gate bias label), device, source ground
  - Self: VDD, RD, RS, gate resistor RG ลงกราวด์ (IG≈0), device
  - Divider: VDD, RD, RS (ถ้ามี), R1/R2 divider, device
  - Feedback: VDD, RD, RG between drain and gate, device, source ground
- ทุก schematic มี label ชื่อ component/ค่า และ data-role=`schematic`, `data-family`, `data-bias`
- ไม่มีสายที่ขัดกับสมการ

## 8. Testing and Validation

### Unit/integration tests
- `tests/test_fet_core.py`: Shockley/eMOSFET equations, cutoff, invalid params,
  dMOSFET positive VGS, eMOSFET threshold, finite validation
- `tests/test_bias_cases.py`:
  - EE01–EE09 defaults: ตรวจ IDQ, VGSQ, VDSQ, node voltages, status SATURATION,
    model_valid True ด้วย tolerance
  - hand-derived exact/approx values (EE02, EE04, EE07, EE09 exact; EE03/EE06/EE08 tolerance)
  - Sensitivity: เปลี่ยน RS, VDD, VG, VT, RD แล้วทิศทาง/ค่าตรงสมการ
  - EE02 VDD=6 -> TRIODE/WARNING, model_valid False
  - EE07 VG=1 (<VT) -> CUTOFF, IDQ=0, not model_valid
  - JFET fixed VG>0 -> InputError
  - invalid inputs: negative VDD, VP>=0, K<=0, VT<=0, RS<=0 self, R1<=0, NaN/inf
  - EE09 other root rejected (physical root only)
- `tests/test_charts.py`: SVG contains labels/units/roles/Q coords consistent with result;
  bias line correct endpoints; load line intercepts; cutoff/triode labels; no mixed axes
- `tests/test_schematics.py`: family-specific markers present/different;
  components per bias (R1/R2, RG, RS); data attrs
- `tests/test_web.py`:
  - GET / 200 and has form + EE01–EE09 links/options
  - POST /analyze each EE01–EE09 (defaults) returns 200 with expected numbers and MODEL_VALID
  - HTML escaping / invalid input returns 400, no SVG/graphs, no MODEL_VALID
  - Sensitivity via web: post changed RS/VT and assert result changes accordingly
  - No hard-code: change inputs and parsed output differs
  - GET /health JSON
- Existing Lab 05 tests must continue pass (do not break CLI)
- `python -m src.verify_ee_cases` script: table EE01–EE09 + sensitivity + limits PASS/FAIL, exit 0 if all pass

### Documentation/evidence
- `docs/validation.md`: add Lab 06 section with:
  - table EE01–EE09 observed values (from real run output) vs expected/hand calculations
  - ≥3 hand equation checks across JFET/dMOSFET/eMOSFET (EE02, EE04/EE06, EE07/EE09)
  - Sensitivity examples with directions (e.g., EE02 RS 1→1.5; EE07 VG 4→3; fallback)
  - Model limits examples (EE02 VDD=6 TRIODE; EE07 VG=1 CUTOFF; invalid VGS JFET)
  - graph correctness evidence: SVG Q coords/graph or screenshots; state actual browser used or NOT RUN truthfully
  - commands run + test output summary
- `README.md`: Lab 06 overview, features, installation (`flask`, matplotlib),
  run command `python run_web.py` (http://127.0.0.1:5000), routes, tests,
  structure, note Lab 05 CLI still works.
- `docs/design.md`/`ideas.md`: keep Lab 05 docs; add Lab06 design reference or leave intact.

## 9. Open Decisions Left to Builder
- Exact CSS styling/responsive layout (simple clean engineering theme ok)
- Exact axis scaling/padding algorithm for SVG charts (choose readable, compute from data)
- Whether to implement Flask app factory (`create_app`) for testability — yes, builder call
- `run_web.py` should call `app.run(host="127.0.0.1", port=5000, debug=False)`; allow `PORT` env optionally
- Do not revert/overwrite user's modified `outputs/transfer_curve.png` unless regenerating intentionally; avoid touching it or regenerate only if needed; don't commit unrelated binary diff unless intentional (builder should inspect and preserve user state; can leave modified file unstaged)
