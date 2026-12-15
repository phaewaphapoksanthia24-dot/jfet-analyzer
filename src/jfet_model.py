"""Shockley transfer characteristic for an N-channel JFET.

Units used everywhere in this module:
    current  -> mA
    voltage  -> V

The pinch-off voltage is always negative, i.e. VP = VGS(off) < 0.
"""

from src.errors import InputError


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Reject parameter sets the Shockley model cannot describe."""
    if idss_ma <= 0:
        raise InputError(
            "IDSS must be greater than 0 mA (got {} mA).".format(idss_ma)
        )
    if vp_v >= 0:
        raise InputError(
            "VP is VGS(off) of an N-channel JFET and must be negative "
            "(got {} V).".format(vp_v)
        )


def transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Drain current in mA at the given gate-source voltage in V.

    Valid range is VP <= VGS <= 0. At or below VP the device is in cutoff
    and the current is 0 mA; above 0 V is outside the scope of this model.
    """
    validate_jfet_params(idss_ma, vp_v)
    if vgs_v > 0:
        raise InputError(
            "VGS = {} V is outside this model; only VP <= VGS <= 0 is "
            "supported.".format(vgs_v)
        )
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2
