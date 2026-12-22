"""Shared N-channel FET device models for Lab 06.

Units used everywhere in this module:
    current  -> mA
    voltage  -> V
    K        -> mA / V^2

Families:
    jfet     : N-channel JFET, Shockley, VP <= VGS <= 0
    dmosfet  : N-channel depletion MOSFET, Shockley, VGS may be positive
    emosfet  : N-channel enhancement MOSFET, square-law with threshold VT
"""

import math

from src.errors import InputError

FAMILIES = {"jfet", "dmosfet", "emosfet"}


def _require_finite(name: str, value: float) -> None:
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError("{} must be a finite number (got {}).".format(name, value))


def validate_device_params(family: str, params: dict) -> None:
    """Reject parameter sets the selected device model cannot describe."""
    if family not in FAMILIES:
        raise InputError(
            "Unknown FET family {!r}; expected one of jfet, dmosfet, emosfet.".format(
                family
            )
        )
    if family in ("jfet", "dmosfet"):
        idss = params.get("idss")
        vp = params.get("vp")
        if idss is None or vp is None:
            raise InputError("idss and vp are required for {}.".format(family))
        _require_finite("IDSS", idss)
        _require_finite("VP", vp)
        if idss <= 0:
            raise InputError("IDSS must be greater than 0 mA (got {} mA).".format(idss))
        if vp >= 0:
            raise InputError(
                "VP is VGS(off) of an N-channel device and must be negative "
                "(got {} V).".format(vp)
            )
        return

    vt = params.get("vt")
    k = params.get("k")
    if vt is None or k is None:
        raise InputError("vt and k are required for emosfet.")
    _require_finite("VT", vt)
    _require_finite("K", k)
    if vt <= 0:
        raise InputError("VT must be greater than 0 V (got {} V).".format(vt))
    if k <= 0:
        raise InputError(
            "K must be greater than 0 mA/V^2 (got {} mA/V^2).".format(k)
        )


def device_current(family: str, vgs_v: float, params: dict) -> float:
    """Return drain current in mA at the given VGS in V.

    Piecewise cutoff is used for every family. JFET VGS above 0 V is rejected
    because the N-channel gate junction is outside the Shockley DC model.
    d-MOSFET VGS above 0 V is valid (depletion-mode device can be enhanced).
    """
    validate_device_params(family, params)
    _require_finite("VGS", vgs_v)

    if family == "jfet":
        if vgs_v > 0:
            raise InputError(
                "VGS = {} V is outside the N-channel JFET model; only "
                "VP <= VGS <= 0 is supported.".format(vgs_v)
            )
        vp = params["vp"]
        if vgs_v <= vp:
            return 0.0
        return params["idss"] * (1.0 - vgs_v / vp) ** 2

    if family == "dmosfet":
        vp = params["vp"]
        if vgs_v <= vp:
            return 0.0
        return params["idss"] * (1.0 - vgs_v / vp) ** 2

    vt = params["vt"]
    if vgs_v <= vt:
        return 0.0
    return params["k"] * (vgs_v - vt) ** 2


def curve_points(
    family: str,
    params: dict,
    vgs_min_v: float,
    vgs_max_v: float,
    steps: int = 101,
) -> list[tuple[float, float]]:
    """Sample (VGS, ID) pairs in mA from vgs_min_v to vgs_max_v."""
    validate_device_params(family, params)
    _require_finite("VGS min", vgs_min_v)
    _require_finite("VGS max", vgs_max_v)
    if vgs_max_v <= vgs_min_v:
        raise InputError(
            "VGS maximum ({}) must be greater than VGS minimum ({}).".format(
                vgs_max_v, vgs_min_v
            )
        )
    if steps < 2:
        raise InputError("steps must be at least 2 (got {}).".format(steps))
    span = vgs_max_v - vgs_min_v
    return [
        (
            vgs_min_v + k * span / steps,
            device_current(family, vgs_min_v + k * span / steps, params),
        )
        for k in range(steps + 1)
    ]
