"""Shockley transfer characteristic for an N-channel JFET.

Units used everywhere in this module:
    current  -> mA
    voltage  -> V

The pinch-off voltage is always negative, i.e. VP = VGS(off) < 0.
"""

from src.errors import InputError

import math
import os


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Reject parameter sets the Shockley model cannot describe."""
    if not math.isfinite(idss_ma) or not math.isfinite(vp_v):
        raise InputError(
            "IDSS ({} mA) and VP ({} V) must be finite numbers.".format(
                idss_ma, vp_v
            )
        )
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
    if not math.isfinite(vgs_v):
        raise InputError("VGS must be a finite number (got {} V).".format(vgs_v))
    if vgs_v > 0:
        raise InputError(
            "VGS = {} V is outside this model; only VP <= VGS <= 0 is "
            "supported.".format(vgs_v)
        )
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def transfer_curve(
    idss_ma: float, vp_v: float, steps: int = 41
) -> list[tuple[float, float]]:
    """Sample the transfer characteristic from VP (cutoff) to 0 V.

    Returns `steps + 1` (VGS, ID) pairs in mA, ordered from VP to 0.
    """
    validate_jfet_params(idss_ma, vp_v)
    if steps < 2:
        raise InputError("steps must be at least 2 (got {}).".format(steps))
    span = 0.0 - vp_v
    return [
        (vp_v + k * span / steps, transfer_current(idss_ma, vp_v, vp_v + k * span / steps))
        for k in range(steps + 1)
    ]


def plot_transfer(
    points: list[tuple[float, float]],
    out_path: str,
    idss_ma: float,
    vp_v: float,
    qpoint: dict | None = None,
    point_label: str = "Q point",
) -> str:
    """Write ID (mA) vs VGS (V) to a PNG and return the path."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    vgs = [p[0] for p in points]
    id_ma = [p[1] for p in points]

    fig, ax = plt.subplots(figsize=(8.0, 5.0), dpi=140)
    ax.plot(vgs, id_ma, color="#07766e", linewidth=2.5, label="Shockley transfer")
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_title("N-channel JFET transfer characteristic")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(min(vgs) - 0.2, max(vgs) + 0.2)
    ax.set_ylim(0, max(id_ma) * 1.15)

    if qpoint is not None:
        qx = qpoint["vgsq_v"]
        qy = qpoint["idq_ma"]
        ax.plot([qx], [qy], marker="o", markersize=8,
                color="#a65a2c", linestyle="none", label=point_label)
        ax.annotate(
            "{} ({:.2f} mA, {:.2f} V)".format(point_label, qy, qx),
            xy=(qx, qy),
            xytext=(12, 14),
            textcoords="offset points",
            color="#815025",
        )

    ax.legend(title="IDSS = {:g} mA, VP = {:g} V".format(idss_ma, vp_v), loc="upper right")
    fig.tight_layout()

    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path
