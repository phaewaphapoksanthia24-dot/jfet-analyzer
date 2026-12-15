"""N-channel JFET self-bias operating point.

Circuit: gate grounded through RG (IG ~ 0), source resistor RS to ground,
drain resistor RD to VDD. Therefore

    VGS = -ID * RS
    VDS = VDD - ID * (RD + RS)

Units: current mA, resistance kOhm, voltage V (mA * kOhm = V).
"""

import math

from src.errors import InputError
from src.jfet_model import transfer_current, validate_jfet_params

_SAT_TOLERANCE_V = 1e-9
_CUTOFF_CURRENT_MA = 1e-9


def _residual(id_ma: float, rs_kohm: float, idss_ma: float, vp_v: float) -> float:
    """g(ID) = ID - ID_Shockley(-ID * RS). Strictly increasing, so one root."""
    vgs_v = -id_ma * rs_kohm
    return id_ma - transfer_current(idss_ma, vp_v, vgs_v)


def solve_qpoint(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> dict:
    """Find the self-bias Q point and classify the operating region.

    Bisection runs on [0, IDSS]: g(0) = -IDSS < 0 and g(IDSS) >= 0, and the
    transfer function is the piecewise one (cutoff below VP), so the only
    root inside the bracket is the physically valid one.
    """
    if not all(math.isfinite(v) for v in (vdd_v, rd_kohm, rs_kohm)):
        raise InputError(
            "VDD, RD and RS must be finite numbers "
            "(got VDD={} V, RD={} kOhm, RS={} kOhm).".format(
                vdd_v, rd_kohm, rs_kohm
            )
        )
    if vdd_v <= 0:
        raise InputError("VDD must be greater than 0 V (got {} V).".format(vdd_v))
    if rd_kohm < 0:
        raise InputError("RD must be 0 kOhm or more (got {} kOhm).".format(rd_kohm))
    if rs_kohm <= 0:
        raise InputError(
            "RS must be greater than 0 kOhm for self-bias (got {} kOhm).".format(
                rs_kohm
            )
        )
    validate_jfet_params(idss_ma, vp_v)

    lo, hi = 0.0, float(idss_ma)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _residual(mid, rs_kohm, idss_ma, vp_v) < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    idq_ma = 0.5 * (lo + hi)

    vgsq_v = -idq_ma * rs_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)
    vds_min_sat_v = vgsq_v - vp_v

    messages = []
    if idq_ma <= _CUTOFF_CURRENT_MA:
        region = "CUTOFF"
        messages.append("WARNING: ID ~ 0 mA; device is in cutoff, no Q point.")
    elif vdsq_v >= vds_min_sat_v - _SAT_TOLERANCE_V:
        region = "SATURATION"
    else:
        region = "TRIODE"
        messages.append(
            "WARNING: VDS = {:.3f} V < VGS - VP = {:.3f} V; "
            "Shockley saturation model is not applicable.".format(
                vdsq_v, vds_min_sat_v
            )
        )

    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vdsq_v": vdsq_v,
        "vds_min_sat_v": vds_min_sat_v,
        "region": region,
        "valid": region == "SATURATION",
        "messages": messages,
    }
