"""Nine N-channel FET bias cases (EE01-EE09) for Lab 06.

Units: voltage V, resistance kOhm, current mA, K in mA/V^2.
"""

import math

from src.errors import InputError
from src.fet_core import device_current, validate_device_params

CASE_ORDER = ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"]

_FAMILY_LABELS = {
    "jfet": "N-channel JFET",
    "dmosfet": "N-channel d-MOSFET",
    "emosfet": "N-channel e-MOSFET",
}
_BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}

INPUT_SPECS = {
    "vdd": {"label": "VDD", "unit": "V", "help": "DC supply voltage"},
    "rd": {"label": "RD", "unit": "kΩ", "help": "Drain resistor"},
    "rs": {"label": "RS", "unit": "kΩ", "help": "Source resistor"},
    "r1": {"label": "R1", "unit": "kΩ", "help": "Divider upper resistor (VDD to gate)"},
    "r2": {"label": "R2", "unit": "kΩ", "help": "Divider lower resistor (gate to ground)"},
    "idss": {"label": "IDSS", "unit": "mA", "help": "Drain saturation current at VGS = 0"},
    "vp": {"label": "VP = VGS(off)", "unit": "V", "help": "Pinch-off voltage, negative for N-channel"},
    "vg": {"label": "VG", "unit": "V", "help": "Gate bias voltage"},
    "vt": {"label": "VT", "unit": "V", "help": "Threshold voltage, positive"},
    "k": {"label": "K", "unit": "mA/V²", "help": "Conduction parameter"},
    "rg": {
        "label": "RG",
        "unit": "kΩ",
        "help": "Drain-to-gate feedback resistor (IG≈0; no ideal DC effect)",
    },
}


def _case(case_id, family, bias, inputs, defaults, notes):
    return {
        "case_id": case_id,
        "family": family,
        "family_label": _FAMILY_LABELS[family],
        "bias": bias,
        "bias_label": _BIAS_LABELS[bias],
        "title": "{} · {}".format(_FAMILY_LABELS[family], _BIAS_LABELS[bias]),
        "inputs": inputs,
        "defaults": defaults,
        "notes": notes,
    }


CASES = {
    "EE01": _case(
        "EE01",
        "jfet",
        "fixed",
        ["vdd", "rd", "idss", "vp", "vg"],
        {"vdd": 15.0, "rd": 2.0, "idss": 8.0, "vp": -4.0, "vg": -2.0},
        "JFET Fixed Bias: source grounded, VGS = VG = -2 V (negative gate bias).",
    ),
    "EE02": _case(
        "EE02",
        "jfet",
        "self",
        ["vdd", "rd", "rs", "idss", "vp"],
        {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "JFET Self-Bias: gate grounded through RG (IG≈0), VGS = -ID*RS.",
    ),
    "EE03": _case(
        "EE03",
        "jfet",
        "divider",
        ["vdd", "rd", "rs", "r1", "r2", "idss", "vp"],
        {
            "vdd": 15.0,
            "rd": 1.0,
            "rs": 1.0,
            "r1": 400.0,
            "r2": 100.0,
            "idss": 8.0,
            "vp": -4.0,
        },
        "JFET Voltage-Divider Bias: VG = 3 V but VGSQ differs because VS = ID*RS.",
    ),
    "EE04": _case(
        "EE04",
        "dmosfet",
        "fixed",
        ["vdd", "rd", "idss", "vp", "vg"],
        {"vdd": 15.0, "rd": 0.5, "idss": 8.0, "vp": -4.0, "vg": 1.0},
        "d-MOSFET Fixed Bias: positive VGS = +1 V is allowed for depletion MOSFET.",
    ),
    "EE05": _case(
        "EE05",
        "dmosfet",
        "self",
        ["vdd", "rd", "rs", "idss", "vp"],
        {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "d-MOSFET Self-Bias: source resistor feedback sets VGS = -ID*RS.",
    ),
    "EE06": _case(
        "EE06",
        "dmosfet",
        "divider",
        ["vdd", "rd", "rs", "r1", "r2", "idss", "vp"],
        {
            "vdd": 15.0,
            "rd": 0.5,
            "rs": 0.2,
            "r1": 400.0,
            "r2": 100.0,
            "idss": 8.0,
            "vp": -4.0,
        },
        "d-MOSFET Voltage-Divider Bias: VG and VS together set VGS.",
    ),
    "EE07": _case(
        "EE07",
        "emosfet",
        "fixed",
        ["vdd", "rd", "vt", "k", "vg"],
        {"vdd": 15.0, "rd": 2.0, "vt": 2.0, "k": 1.0, "vg": 4.0},
        "e-MOSFET Fixed Bias: VGS must exceed VT to conduct; below VT is Cutoff.",
    ),
    "EE08": _case(
        "EE08",
        "emosfet",
        "divider",
        ["vdd", "rd", "rs", "r1", "r2", "vt", "k"],
        {
            "vdd": 15.0,
            "rd": 2.0,
            "rs": 0.5,
            "r1": 200.0,
            "r2": 100.0,
            "vt": 2.0,
            "k": 0.5,
        },
        "e-MOSFET Voltage-Divider Bias: choose the physical root with VGS > VT.",
    ),
    "EE09": _case(
        "EE09",
        "emosfet",
        "feedback",
        ["vdd", "rd", "vt", "k", "rg"],
        {"vdd": 12.0, "rd": 2.0, "vt": 2.0, "k": 1.0, "rg": 10000.0},
        "e-MOSFET Drain-to-Gate Feedback: VGS = VG = VD = VDD - ID*RD; IG≈0 so RG has no ideal DC effect.",
    ),
}

_CUTOFF_EPS_MA = 1e-9
_REGION_TOL_V = 1e-9


def _parse_float(case_id, key, raw_value):
    spec = INPUT_SPECS[key]
    if raw_value is None:
        raise InputError("{}: {} is required.".format(case_id, spec["label"]))
    if isinstance(raw_value, bool):
        raise InputError(
            "{}: {} must be a number (got {!r}).".format(
                case_id, spec["label"], raw_value
            )
        )
    if isinstance(raw_value, str):
        text = raw_value.strip()
        if not text:
            raise InputError("{}: {} is required.".format(case_id, spec["label"]))
        try:
            value = float(text)
        except ValueError:
            raise InputError(
                "{}: {} must be a number (got {!r}).".format(
                    case_id, spec["label"], raw_value
                )
            )
    elif isinstance(raw_value, (int, float)):
        value = float(raw_value)
    else:
        raise InputError(
            "{}: {} must be a number (got {!r}).".format(
                case_id, spec["label"], raw_value
            )
        )
    if not math.isfinite(value):
        raise InputError(
            "{}: {} must be finite (got {} {}).".format(
                case_id, spec["label"], value, spec["unit"]
            )
        )
    return value


def _parse_inputs(case_id, raw_inputs):
    meta = CASES[case_id]
    if not isinstance(raw_inputs, dict):
        raise InputError("{}: inputs must be a mapping.".format(case_id))
    values = {}
    for key in meta["inputs"]:
        if key not in raw_inputs:
            raise InputError(
                "{}: {} is required.".format(case_id, INPUT_SPECS[key]["label"])
            )
        values[key] = _parse_float(case_id, key, raw_inputs[key])
    return values


def _validate_circuit(case_id, meta, values):
    bias = meta["bias"]
    family = meta["family"]
    if values["vdd"] <= 0:
        raise InputError(
            "{}: VDD must be greater than 0 V (got {} V).".format(case_id, values["vdd"])
        )
    if values["rd"] < 0:
        raise InputError(
            "{}: RD must be 0 kΩ or more (got {} kΩ).".format(case_id, values["rd"])
        )
    rs = values.get("rs", 0.0)
    if values["rd"] + rs <= 0:
        raise InputError(
            "{}: RD + RS must be greater than 0 kΩ so the Drain Load Line is defined.".format(
                case_id
            )
        )
    if bias == "self":
        if values["rs"] <= 0:
            raise InputError(
                "{}: RS must be greater than 0 kΩ for self-bias (got {} kΩ).".format(
                    case_id, values["rs"]
                )
            )
    if bias == "divider":
        if values["r1"] <= 0:
            raise InputError(
                "{}: R1 must be greater than 0 kΩ (got {} kΩ).".format(
                    case_id, values["r1"]
                )
            )
        if values["r2"] <= 0:
            raise InputError(
                "{}: R2 must be greater than 0 kΩ (got {} kΩ).".format(
                    case_id, values["r2"]
                )
            )
        if values["rs"] < 0:
            raise InputError(
                "{}: RS must be 0 kΩ or more (got {} kΩ).".format(case_id, values["rs"])
            )
    if bias == "feedback":
        if values["rd"] <= 0:
            raise InputError(
                "{}: RD must be greater than 0 kΩ for feedback bias (got {} kΩ).".format(
                    case_id, values["rd"]
                )
            )
        if values["rg"] <= 0:
            raise InputError(
                "{}: RG must be greater than 0 kΩ (got {} kΩ).".format(
                    case_id, values["rg"]
                )
            )
    params = _device_params(family, values)
    validate_device_params(family, params)
    return params


def _device_params(family, values):
    if family in ("jfet", "dmosfet"):
        return {"idss": values["idss"], "vp": values["vp"]}
    return {"vt": values["vt"], "k": values["k"]}


def _device_for_bisection(family, params, vgs_v):
    """Piecewise device current used only to bracket/root-find.

    For JFET, VGS above 0 is outside the model; clamp to IDSS for the bracket
    and reject a final VGS > 0 after solving.
    """
    if family == "jfet" and vgs_v >= 0:
        return params["idss"]
    return device_current(family, vgs_v, params)


def _solve_bisection(family, params, vgs_of_id):
    device_at_zero = _device_for_bisection(family, params, vgs_of_id(0.0))
    upper = device_at_zero + 1.0
    if not math.isfinite(upper):
        raise InputError("Circuit parameters produce a non-finite current bracket.")

    def residual(id_ma):
        return id_ma - _device_for_bisection(family, params, vgs_of_id(id_ma))

    if residual(0.0) >= 0:
        return 0.0
    lo, hi = 0.0, upper
    if residual(hi) < 0:
        raise InputError("Unable to bracket a physical Q-point root.")
    converged = False
    for _ in range(500):
        mid = lo + 0.5 * (hi - lo)
        if mid == lo or mid == hi:
            converged = True
            break
        if residual(mid) < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-12 * max(1.0, abs(lo), abs(hi)):
            converged = True
            break
    if not converged:
        raise InputError("Solver did not converge to a physical Q-point root.")
    return lo + 0.5 * (hi - lo)


def _fmt(value, digits=4):
    if value != 0.0 and abs(value) < 0.0005:
        return "{:.6g}".format(value)
    return "{:.{d}f}".format(value, d=digits)


def _build_steps(meta, values, result):
    family = meta["family"]
    bias = meta["bias"]
    idq = result["idq_ma"]
    vgsq = result["vgsq_v"]
    vdsq = result["vdsq_v"]
    if family in ("jfet", "dmosfet"):
        device_formula = "Shockley: ID = IDSS (1 - VGS/VP)^2"
        device_sub = "IDSS = {:g} mA, VP = {:g} V, VGS = {} V".format(
            values["idss"], values["vp"], _fmt(vgsq)
        )
        region_formula = "Saturation check: VDS >= VGS - VP"
        region_sub = "VDS = {} V, VGS - VP = {} V".format(
            _fmt(vdsq), _fmt(result["vds_min_sat_v"])
        )
    else:
        device_formula = "Square-law: ID = K (VGS - VT)^2 when VGS > VT; 0 otherwise"
        device_sub = "K = {:g} mA/V², VT = {:g} V, VGS = {} V".format(
            values["k"], values["vt"], _fmt(vgsq)
        )
        region_formula = "Saturation check: VDS >= VGS - VT"
        region_sub = "VDS = {} V, VGS - VT = {} V".format(
            _fmt(vdsq), _fmt(result["vds_min_sat_v"])
        )

    if bias == "fixed":
        bias_formula = "Fixed bias: VGS = VG"
        bias_sub = "VG = {:g} V, source grounded (RS = 0 kΩ)".format(values["vg"])
    elif bias == "self":
        bias_formula = "Self-bias: VG ≈ 0, VGS = -ID * RS"
        bias_sub = "RS = {:g} kΩ → VGS = -ID * {:g}".format(
            values["rs"], values["rs"]
        )
    elif bias == "divider":
        bias_formula = "Voltage divider: VG = VDD*R2/(R1+R2), VGS = VG - ID*RS"
        bias_sub = "VG = {:g}*{:g}/({:g}+{:g}) = {} V; RS = {:g} kΩ".format(
            values["vdd"],
            values["r2"],
            values["r1"],
            values["r2"],
            _fmt(result["vg_v"]),
            values["rs"],
        )
    else:
        bias_formula = (
            "Drain-to-gate feedback: VGS = VG = VD = VDD - ID*RD "
            "(IG≈0; RG has no ideal DC effect)"
        )
        bias_sub = "VDD = {:g} V, RD = {:g} kΩ, RG = {:g} kΩ".format(
            values["vdd"], values["rd"], values.get("rg", 0.0)
        )

    steps = [
        {
            "name": "Device model",
            "formula": device_formula,
            "substitution": device_sub,
            "result": "IDQ = {} mA".format(_fmt(idq)),
        },
        {
            "name": "Bias relation",
            "formula": bias_formula,
            "substitution": bias_sub,
            "result": "VGSQ = {} V".format(_fmt(vgsq)),
        },
        {
            "name": "Node voltages",
            "formula": "VS = ID*RS, VD = VDD - ID*RD, VDS = VD - VS",
            "substitution": "IDQ = {} mA, RS = {:g} kΩ, RD = {:g} kΩ, VDD = {:g} V".format(
                _fmt(idq),
                values.get("rs", 0.0),
                values["rd"],
                values["vdd"],
            ),
            "result": "VG = {} V, VS = {} V, VD = {} V, VDSQ = {} V".format(
                _fmt(result["vg_v"]),
                _fmt(result["vs_v"]),
                _fmt(result["vd_v"]),
                _fmt(vdsq),
            ),
        },
        {
            "name": "Operating region",
            "formula": region_formula,
            "substitution": region_sub,
            "result": "{} ({})".format(
                result["region"],
                "MODEL_VALID" if result["model_valid"] else "not a valid saturation Q point",
            ),
        },
    ]
    return steps


def analyze(case_id, raw_inputs):
    """Validate inputs, solve Q-point, classify region and build explanation."""
    if case_id not in CASES:
        raise InputError(
            "Unknown case {!r}; expected one of {}.".format(
                case_id, ", ".join(CASE_ORDER)
            )
        )
    meta = CASES[case_id]
    values = _parse_inputs(case_id, raw_inputs)
    params = _validate_circuit(case_id, meta, values)
    family = meta["family"]
    bias = meta["bias"]
    rs = values.get("rs", 0.0)
    rd = values["rd"]
    vdd = values["vdd"]

    if bias == "fixed":
        vg_v = values["vg"]
        if family == "jfet" and vg_v > 0:
            raise InputError(
                "{}: VGS = VG = {:g} V > 0 is outside the N-channel JFET model "
                "(requires VP <= VGS <= 0).".format(case_id, vg_v)
            )
        vgsq_v = vg_v
        idq_ma = device_current(family, vgsq_v, params)
        vg_v = vgsq_v
    elif bias == "self":
        vg_v = 0.0

        def vgs_of_id(id_ma):
            return -id_ma * rs

        idq_ma = _solve_bisection(family, params, vgs_of_id)
        vgsq_v = vgs_of_id(idq_ma)
    elif bias == "divider":
        r_sum = values["r1"] + values["r2"]
        if not math.isfinite(r_sum) or r_sum <= 0:
            raise InputError(
                "{}: R1 + R2 overflows or is not positive finite.".format(case_id)
            )
        vg_v = vdd * (values["r2"] / r_sum)
        if not math.isfinite(vg_v):
            raise InputError(
                "{}: divider gate voltage VG is non-finite.".format(case_id)
            )

        def vgs_of_id(id_ma):
            return vg_v - id_ma * rs

        idq_ma = _solve_bisection(family, params, vgs_of_id)
        vgsq_v = vgs_of_id(idq_ma)
    else:  # feedback
        def vgs_of_id(id_ma):
            return vdd - id_ma * rd

        idq_ma = _solve_bisection(family, params, vgs_of_id)
        vgsq_v = vgs_of_id(idq_ma)
        vg_v = vdd - idq_ma * rd  # gate tied to drain through RG, IG≈0

    if not math.isfinite(idq_ma):
        raise InputError("{}: solver returned a non-finite current.".format(case_id))
    if idq_ma < 0 and idq_ma > -1e-9:
        idq_ma = 0.0

    vs_v = idq_ma * rs
    vd_v = vdd - idq_ma * rd
    if bias == "fixed":
        vgsq_v = vg_v - vs_v
    elif bias == "feedback":
        vg_v = vd_v
        vgsq_v = vd_v - vs_v
    else:
        vgsq_v = vg_v - vs_v
    vdsq_v = vd_v - vs_v

    if family == "jfet":
        if vgsq_v > 1e-9:
            raise InputError(
                "{}: VGSQ = {:g} V > 0 is outside the N-channel JFET model "
                "(requires VP <= VGS <= 0).".format(case_id, vgsq_v)
            )
        if vgsq_v > 0:
            vgsq_v = 0.0

    if family in ("jfet", "dmosfet"):
        vds_min_sat_v = vgsq_v - params["vp"]
    else:
        vds_min_sat_v = vgsq_v - params["vt"]

    for label, derived in (
        ("VG", vg_v),
        ("VS", vs_v),
        ("VD", vd_v),
        ("VGSQ", vgsq_v),
        ("VDSQ", vdsq_v),
        ("VDS(sat)", vds_min_sat_v),
    ):
        if not math.isfinite(derived):
            raise InputError(
                "{}: circuit parameters produce a non-finite {} voltage.".format(
                    case_id, label
                )
            )

    messages = []
    if idq_ma <= _CUTOFF_EPS_MA:
        idq_ma = 0.0
        region = "CUTOFF"
        model_valid = False
        messages.append(
            "WARNING: IDQ ≈ 0 mA; device is in cutoff and has no conducting saturation Q point."
        )
    elif vdsq_v >= vds_min_sat_v - _REGION_TOL_V:
        region = "SATURATION"
        model_valid = True
    else:
        region = "TRIODE"
        model_valid = False
        limit_name = "VP" if family in ("jfet", "dmosfet") else "VT"
        messages.append(
            "WARNING: VDS = {:.3f} V < VGS - {} = {:.3f} V; the saturation "
            "model is not applicable.".format(vdsq_v, limit_name, vds_min_sat_v)
        )

    result = {
        "case_id": case_id,
        "family": family,
        "family_label": meta["family_label"],
        "bias": bias,
        "bias_label": meta["bias_label"],
        "title": meta["title"],
        "inputs": values,
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vdsq_v": vdsq_v,
        "vg_v": vg_v,
        "vs_v": vs_v,
        "vd_v": vd_v,
        "vds_min_sat_v": vds_min_sat_v,
        "region": region,
        "status": region,
        "valid": model_valid,
        "model_valid": model_valid,
        "messages": messages,
    }
    result["steps"] = _build_steps(meta, values, result)
    return result
