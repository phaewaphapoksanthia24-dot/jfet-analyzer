# JFET Bias Checker — Design Document

> ENG29 2121 · Lab 05 · Individual JFET Project
> โปรเจกต์: `jfet-analyzer` · รูปแบบ: Python CLI + matplotlib

---

## 1. Problem Statement

**ผู้ใช้:** นักศึกษา Electrical Engineering ที่ทำแลปวงจร JFET และต้องรายงานค่า Q-point

**ปัญหา:** การหาจุดทำงานของ N-channel JFET แบบ self-bias ต้องแก้สมการสองสมการพร้อมกัน
(Shockley transfer + `V_GS = -I_D R_S`) ด้วยมือทุกครั้งที่เปลี่ยนค่า `R_D`/`R_S`
ทำให้เกิดข้อผิดพลาด 2 แบบที่พบบ่อย:

1. คำนวณเลขผิดหรือใช้หน่วยผสมกัน (mA กับ Ω)
2. ได้ตัวเลข Q-point ที่ "ดูถูก" แต่ JFET ไม่ได้อยู่ในบริเวณ saturation จริง
   จึงเป็นผลที่แบบจำลอง Shockley อธิบายไม่ได้

**ประโยชน์:** โปรแกรมรับค่าออกแบบวงจรแล้วคืน Q-point พร้อม **สถานะการทำงาน**
และกราฟ transfer ที่มีจุด Q ทับอยู่ ผู้ใช้จึงเห็นทั้งตัวเลขและที่มาของตัวเลขในคำสั่งเดียว

---

## 2. Goals / Non-goals

### Goals
- คำนวณ transfer characteristic ตามสมการ Shockley ภายในช่วงที่โมเดลใช้ได้
- หา Q-point ของ self-bias และรายงาน `I_DQ`, `V_GSQ`, `V_DSQ`
- ตรวจ physical region และเตือนเมื่อสมมติฐาน saturation ใช้ไม่ได้
- แสดงหน่วย `mA`, `kΩ`, `V` อย่างสม่ำเสมอทั้งระบบ
- สร้างหลักฐานตรวจสอบย้อนกลับได้ (`docs/validation.md` + สคริปต์รันเคส)

### Non-goals (Out-of-Scope)
- MOSFET, P-channel JFET, BJT
- AC analysis, Bode plot, small-signal model, gm/ro
- SPICE/ngspice co-simulation
- Web UI / Flask / GUI / REST API
- ออกแบบค่าองค์ประกอบให้อัตโนมัติ (synthesis) — โปรแกรม **วิเคราะห์** ค่าที่ผู้ใช้ป้อนเท่านั้น
- Monte Carlo / tolerance / temperature sweep

**เหตุผลของขอบเขต:** ใบงานกำหนดขอบเขต DC transfer + DC self-bias ของ N-channel JFET
หนึ่งชนิด และจำกัดเวลา Lab 3 ชั่วโมง การเพิ่ม AC หรือ SPICE จะทำให้ตรวจสอบไม่ทัน
และไม่ได้คะแนนใน rubric ส่วนใดเลย

---

## 3. Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| FR-01 | สร้างชุดข้อมูล transfer curve ตั้งแต่ `V_GS = V_P` ถึง `V_GS = 0` ตามจำนวนช่วงที่กำหนด | `IDSS` (mA), `VP` (V), `steps` | list ของ `(VGS, ID)` |
| FR-02 | คำนวณ `I_D` ที่ `V_GS` ใด ๆ ตาม Shockley และจัดการช่วงขอบ | `IDSS`, `VP`, `VGS` | `ID` (mA) หรือ error |
| FR-03 | วาดกราฟ `I_D (mA)` vs `V_GS (V)` พร้อมแกน หน่วย legends และจุด Q (ถ้ามี) | ผลจาก FR-01 + Q-point | ไฟล์ PNG |
| FR-04 | หา Q-point ของ self-bias โดยเลือก root ที่อยู่ในช่วง `V_P ≤ V_GS ≤ 0` | `VDD`, `RD`, `RS`, `IDSS`, `VP` | `IDQ`, `VGSQ`, `VDSQ` |
| FR-05 | ตรวจ operating region และออก Warning เมื่อโมเดลไม่ครอบคลุม + แสดงผลแบบมีหน่วย | ผลจาก FR-04 | ตารางข้อความ + exit code |

## 4. Non-functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | ใช้หน่วย `mA` / `kΩ` / `V` ทั้งระบบ และพิมพ์หน่วยกำกับทุกค่าที่แสดง |
| NFR-02 | อินพุตที่ไม่ผ่าน validation ต้องจบด้วยข้อความ error ที่ระบุสาเหตุและ exit code `2` โดยไม่พิมพ์ผลลัพธ์ตัวเลขใด ๆ |
| NFR-03 | ทำงานแบบ offline ด้วย Python Standard Library + `matplotlib` เท่านั้น ไม่มี dependency อื่น |

## 5. Acceptance Criteria

| ID | กรณี | Input | Expected Behavior |
|---|---|---|---|
| AC-01 | Transfer ที่ `V_GS = 0` | `IDSS = 8 mA`, `VP = -4 V`, `VGS = 0` | `I_D = 8.000 mA` (= `IDSS`) |
| AC-02 | Transfer ที่ cutoff | `VGS = V_P = -4 V` | `I_D = 0.000 mA` และสถานะ Cutoff |
| AC-03 | Transfer ที่กึ่งกลาง | `VGS = -2 V` | `I_D = 2.000 mA` (คำนวณมือ: `8(1-0.5)² = 2`) |
| AC-04 | Self-bias ปกติ | `VDD = 15, RD = 2, RS = 1 kΩ, IDSS = 8 mA, VP = -4 V` | `IDQ ≈ 2.000 mA`, `VGSQ ≈ -2.000 V`, `VDSQ ≈ 9.000 V`, สถานะ **Saturation** |
| AC-05 | Self-bias ที่โมเดลไม่ครอบคลุม | เปลี่ยนเฉพาะ `VDD = 6 V` | ต้องพิมพ์ **WARNING** ว่าไม่ผ่าน `V_DS ≥ V_GS − V_P` และไม่รายงานว่าเป็น Q-point ที่ใช้ได้ |
| AC-06 | อินพุตผิดขอบเขต | `VP = +4 V` หรือ `VGS = +1 V` | error message ระบุว่า `V_P` ต้องติดลบ / `V_GS > 0` อยู่นอกขอบเขต + exit code `2` |

## 6. Input / Output Contract

### Input

| ชื่อ | หน่วย | ขอบเขตที่ยอมรับ | หมายเหตุ |
|---|---|---|---|
| `IDSS` | mA | `> 0` | กระแส drain ที่ `V_GS = 0` |
| `VP` | V | `< 0` | ใช้ `V_P = V_GS(off)` แบบติดลบตามใบงาน |
| `VGS` | V | `V_P ≤ VGS ≤ 0` | `≤ V_P` คือ cutoff, `> 0` อยู่นอกขอบเขต |
| `VDD` | V | `> 0` | แหล่งจ่าย DC |
| `RD` | kΩ | `≥ 0` | `0` หมายถึง drain ต่อตรงกับ `VDD` |
| `RS` | kΩ | `> 0` | ต้องมีsource resistor จึงเป็น self-bias |
| `steps` | จำนวนช่วง | `≥ 2` | จำนวนช่วงของกราฟ |

### Output (self-bias)

```json
{
  "idq_ma": 2.0,
  "vgsq_v": -2.0,
  "vdsq_v": 9.0,
  "vds_min_sat_v": 2.0,
  "region": "SATURATION",
  "valid": true,
  "messages": []
}
```

### กรณีที่ให้คำตอบไม่ได้อย่างน่าเชื่อถือ
- `V_DS < V_GS − V_P` → `region = "TRIODE"`, `valid = false`, มี WARNING (โมเดล Shockley ใช้อ้างอิง Q-point ไม่ได้)
- `VGS > 0` หรือ `VP ≥ 0` → ไม่คำนวณต่อ ส่ง `InputError`

## 7. Architecture / Data Flow

```mermaid
flowchart LR
    A["User Inputs<br/>CLI arguments<br/>IDSS, VP, VDD, RD, RS"] --> B["Validate<br/>units / ranges<br/>error != result"]
    B -->|"params OK"| C["Transfer Model<br/>jfet_model.py<br/>ID(VGS) · curve samples"]
    B -->|"params OK"| D["Self-Bias Solver<br/>self_bias.py<br/>bisection · region check"]
    C --> E["Results<br/>table + PNG plot<br/>valid / WARNING"]
    D --> E
    D -->|"Q point"| C
    E --> F["Student Verify<br/>validation.md · J1–J6"]
    B -->|"invalid"| G["InputError<br/>exit code 2"]
```

### Module boundaries

| Module | รับ | คืน | ไม่ทำ |
|---|---|---|---|
| `src/jfet_model.py` | `IDSS`, `VP`, `VGS` | `ID` (mA), curve samples, PNG | ไม่รู้จัก `VDD`/`RD`/`RS` |
| `src/self_bias.py` | `VDD`, `RD`, `RS`, `IDSS`, `VP` | dict Q-point + region | ไม่วาดกราฟ |
| `src/cli.py` | argv | ข้อความบนจอ + exit code | ไม่คำนวณฟิสิกส์เอง |

---

## 8. Design Decisions

1. **เลือก CLI ไม่ใช่ Jupyter** — รันซ้ำและตรวจย้อนหลังได้ด้วยคำสั่งเดียว ตรงกับหลักฐานที่ rubric ต้องการ
2. **bisection บน `[0, IDSS]` ไม่ใช่สูตร quadratic** — ฟังก์ชัน `g(I_D) = I_D − I_D(Shockley)` เป็นฟังก์ชันเพิ่มแบบ strict และเปลี่ยนเครื่องหมายที่ปลายช่วงทั้งสองข้าง จึงได้ root เดียวที่อยู่ในช่วงฟิสิกส์โดยไม่ต้องเดาว่ารากไหนถูก
3. **ใช้ transfer function แบบ piecewise (cutoff → 0)** ในการหา root — ถ้าใช้สมการกำลังสองต่อเนื่องเกิน `V_P` จะเกิดรากปลอมที่ `V_GS < V_P` ซึ่งไม่มีอยู่จริงในอุปกรณ์
4. **แยก `jfet_model` กับ `self_bias`** — transfer ใช้ซ้ำได้กับงานอื่น และ self-bias ไม่ผูกกับวิธีวาดกราฟ
5. **`VGS > 0` เป็น error ไม่ใช่ warning** — ใบงานระบุชัดว่าอยู่นอกขอบเขตของ Lab นี้
6. **ทุกพารามิเตอร์ใน I/O contract ต้องเรียกใช้ได้จริงจาก CLI** — `transfer --vgs` ใช้ตรวจ AC-01..AC-03 และ `qpoint --plot` ใช้วาดจุด Q บนเส้นโค้งตาม FR-03 ค่าที่ระบุในสัญญาแต่ไม่มีคำสั่งใดใช้จะตรวจไม่ได้ และถือว่าไม่ครบ

**Design reviewed and approved by me.**

เหตุผล: โครงสร้างแยก Validation / Transfer / Self-Bias ทำให้ตรวจแต่ละส่วนด้วยมือได้ทีละส่วน
(Transfer ด้วย AC-01..03 และ Self-Bias ด้วย AC-04..06) และไม่มีส่วนใดที่คำนวณฟิสิกส์ซ้ำสองที่
