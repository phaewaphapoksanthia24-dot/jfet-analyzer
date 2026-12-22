"""Server-side SVG charts for Lab 06 FET Q-point analysis.

Two separate charts are produced so the Transfer Characteristic x Bias Line
graph is never confused with the DC Drain Load Line (VDS vs ID) graph.
"""

from html import escape
import math

from src.bias_cases import CASES
from src.fet_core import curve_points

_WIDTH = 640
_HEIGHT = 442
_LEFT = 74.0
_RIGHT = 618.0
_TOP = 54.0
_BOTTOM = 352.0

_COLORS = {
    "ink": "#17344b",
    "navy": "#103658",
    "teal": "#087d87",
    "brown": "#bd7332",
    "blue": "#4a6c9f",
    "muted": "#486275",
    "grid": "#e1ebf0",
    "axis": "#91a8b5",
    "warn": "#a65a2c",
    "warn_bg": "#fff4ea",
}


def _n(value, digits=6):
    if value == 0:
        value = 0.0
    return ("{:.%df}" % digits).format(value)


def _axis_num(value):
    if value == 0:
        return "0"
    return "{:.4g}".format(value)


def _map(value, lo, hi, p0, p1):
    if hi == lo:
        return p0
    return p0 + (value - lo) / (hi - lo) * (p1 - p0)


def _nice_ticks(lo, hi, count=6):
    if hi <= lo:
        return [lo]
    raw_step = (hi - lo) / float(count)
    magnitude = 10.0 ** math.floor(math.log10(raw_step))
    norm = raw_step / magnitude
    if norm <= 1.0:
        step = magnitude
    elif norm <= 2.0:
        step = 2.0 * magnitude
    elif norm <= 5.0:
        step = 5.0 * magnitude
    else:
        step = 10.0 * magnitude
    start = math.ceil((lo - 1e-12) / step) * step
    ticks = []
    value = start
    while value <= hi + step * 1e-9 and len(ticks) < 20:
        if abs(value) < step * 1e-9:
            value = 0.0
        ticks.append(value)
        value += step
    return ticks


def _clip_segment(x0, y0, x1, y1, xmin, xmax, ymin, ymax):
    """Liang-Barsky segment clipping to an axis-aligned box."""
    dx = x1 - x0
    dy = y1 - y0
    p = [-dx, dx, -dy, dy]
    q = [x0 - xmin, xmax - x0, y0 - ymin, ymax - y0]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return None
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return None
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return None
                if t < u2:
                    u2 = t
    return (
        x0 + u1 * dx,
        y0 + u1 * dy,
        x0 + u2 * dx,
        y0 + u2 * dy,
    )


def _params_for(result):
    inputs = result["inputs"]
    family = result["family"]
    if family in ("jfet", "dmosfet"):
        return {"idss": inputs["idss"], "vp": inputs["vp"]}
    return {"vt": inputs["vt"], "k": inputs["k"]}


def _est_text_width(text, font_size):
    """Conservative pixel-width estimate for proportional sans-serif SVG text."""
    return len(text) * font_size * 0.56


def _swap_escape(text):
    return escape(str(text), quote=True)


def _axis_frame(svg_parts, xmin, xmax, ymax, x_label, title):
    # Plot frame and grid.
    svg_parts.append(
        '<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" '
        'fill="#fbfdff" stroke="#ccdce5"/>'.format(
            _LEFT, _TOP, _RIGHT - _LEFT, _BOTTOM - _TOP
        )
    )
    for tick in _nice_ticks(0.0, ymax, 5):
        py = _map(tick, 0.0, ymax, _BOTTOM, _TOP)
        svg_parts.append(
            '<line x1="{:.1f}" y1="{:.1f}" x2="{:.1f}" y2="{:.1f}" '
            'stroke="{}" stroke-width="1"/>'.format(
                _LEFT, py, _RIGHT, py, _COLORS["grid"]
            )
        )
        svg_parts.append(
            '<text x="{:.1f}" y="{:.1f}" text-anchor="end" font-size="12" '
            'fill="{}">{}</text>'.format(
                _LEFT - 8, py + 4, _COLORS["muted"], _axis_num(tick)
            )
        )
    for tick in _nice_ticks(xmin, xmax, 5):
        px = _map(tick, xmin, xmax, _LEFT, _RIGHT)
        svg_parts.append(
            '<line x1="{:.1f}" y1="{:.1f}" x2="{:.1f}" y2="{:.1f}" '
            'stroke="{}" stroke-width="1"/>'.format(
                px, _TOP, px, _BOTTOM, _COLORS["grid"]
            )
        )
        svg_parts.append(
            '<text x="{:.1f}" y="{:.1f}" text-anchor="middle" font-size="12" '
            'fill="{}">{}</text>'.format(
                px, _BOTTOM + 18, _COLORS["muted"], _axis_num(tick)
            )
        )
    svg_parts.append(
        '<line x1="{:.1f}" y1="{:.1f}" x2="{:.1f}" y2="{:.1f}" '
        'stroke="{}" stroke-width="2"/>'.format(
            _LEFT, _BOTTOM, _RIGHT, _BOTTOM, _COLORS["axis"]
        )
    )
    svg_parts.append(
        '<line x1="{:.1f}" y1="{:.1f}" x2="{:.1f}" y2="{:.1f}" '
        'stroke="{}" stroke-width="2"/>'.format(
            _LEFT, _TOP, _LEFT, _BOTTOM, _COLORS["axis"]
        )
    )
    svg_parts.append(
        '<text x="{:.1f}" y="{:.1f}" font-size="12.5" fill="{}">ID (mA)</text>'.format(
            _LEFT + 7, _TOP + 16, _COLORS["muted"]
        )
    )
    svg_parts.append(
        '<text x="{:.1f}" y="{:.1f}" text-anchor="end" font-size="12.5" '
        'fill="{}">{}</text>'.format(
            _RIGHT, _BOTTOM + 36, _COLORS["muted"], _swap_escape(x_label)
        )
    )
    svg_parts.append(
        '<text x="{:.1f}" y="30" font-size="15" font-weight="700" '
        'fill="{}">{}</text>'.format(_LEFT, _COLORS["navy"], _swap_escape(title))
    )


def _warning_banner(svg_parts, status):
    warning = (
        "CUTOFF — no conducting saturation Q point"
        if status == "CUTOFF"
        else "WARNING: {} — model not valid".format(status)
    )
    y_text = _BOTTOM + 56
    svg_parts.append(
        '<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="20" rx="4" '
        'fill="{}" stroke="{}" stroke-width="0.8"/>'.format(
            _LEFT, y_text - 14, _RIGHT - _LEFT, _COLORS["warn_bg"], _COLORS["warn"]
        )
    )
    svg_parts.append(
        '<text x="{:.1f}" y="{:.1f}" font-size="12" font-weight="700" '
        'fill="{}">{}</text>'.format(
            _LEFT + 8, y_text, _COLORS["warn"], _swap_escape(warning)
        )
    )


def _marker(svg_parts, status, cx, cy, data_attrs, label, color):
    role = "cutoff-point" if status == "CUTOFF" else "qpoint"
    attrs = " ".join(
        '{}="{}"'.format(key, _swap_escape(value)) for key, value in data_attrs
    )
    svg_parts.append(
        '<circle data-role="{}" {} cx="{:.2f}" cy="{:.2f}" r="7" '
        'fill="{}" stroke="#ffffff" stroke-width="2.5"/>'.format(
            role, attrs, cx, cy, color
        )
    )
    font_size = 12.5
    est_w = _est_text_width(label, font_size)
    if cx + 10 + est_w <= _RIGHT - 2:
        tx = max(cx + 10, _LEFT + 4)
        anchor = "start"
    elif cx - 10 - est_w >= _LEFT + 2:
        tx = min(cx - 10, _RIGHT - 4)
        anchor = "end"
    elif cx >= 0.5 * (_LEFT + _RIGHT):
        tx = _RIGHT - 4
        anchor = "end"
    else:
        tx = _LEFT + 4
        anchor = "start"
    ty = cy + 18 if cy < _TOP + 24 else max(cy - 10, _TOP + 16)
    ty = min(ty, _BOTTOM - 8)
    svg_parts.append(
        '<text x="{:.1f}" y="{:.1f}" text-anchor="{}" font-size="{}" '
        'font-weight="700" fill="{}">{}</text>'.format(
            tx, ty, anchor, font_size, _COLORS["navy"], _swap_escape(label)
        )
    )


def render_transfer_bias_svg(result: dict) -> str:
    """Render the Transfer Characteristic x Bias Line chart as inline SVG."""
    family = result["family"]
    bias = result["bias"]
    inputs = result["inputs"]
    params = _params_for(result)
    vgsq = result["vgsq_v"]
    idq = result["idq_ma"]
    status = result["status"]
    model_valid = result["model_valid"]

    if family in ("jfet", "dmosfet"):
        xmin = min(result["inputs"]["vp"], vgsq - 0.5)
        if family == "jfet":
            # For JFET the valid transfer model stops at VGS = 0.
            xmax = 0.0
        else:
            xmax = max(0.0, vgsq + 1.0)
    else:
        vt = inputs["vt"]
        xmin = min(0.0, vgsq - 0.5)
        xmax = max(vt + 2.0, vgsq + 1.0)
    if xmax <= xmin:
        xmax = xmin + 1.0

    points = curve_points(family, params, xmin, xmax, steps=120)
    max_curve_id = max(current for _, current in points) if points else 0.0
    ymax_raw = max(max_curve_id, idq, 1e-6)
    ymax = ymax_raw * 1.15

    if bias == "fixed":
        formula = "VGS=VG"
        vg = result["vg_v"]
        line_raw = (vg, 0.0, vg, ymax)
    elif bias == "self":
        formula = "VGS=-ID*RS"
        rs = inputs["rs"]
        line_raw = (0.0, 0.0, -ymax * rs, ymax)
    elif bias == "divider":
        formula = "VGS=VG-ID*RS"
        vg = result["vg_v"]
        rs = inputs["rs"]
        line_raw = (vg, 0.0, vg - ymax * rs, ymax)
    else:
        formula = "VGS=VDD-ID*RD"
        vdd = inputs["vdd"]
        rd = inputs["rd"]
        line_raw = (vdd, 0.0, vdd - ymax * rd, ymax)

    line_clipped = _clip_segment(
        line_raw[0], line_raw[1], line_raw[2], line_raw[3],
        xmin, xmax, 0.0, ymax,
    )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" '
        'role="img" aria-label="Transfer characteristic and bias line" '
        'data-role="transfer-bias-chart" data-family="{}" data-bias="{}" '
        'data-status="{}" data-xmin="{}" data-xmax="{}" data-ymin="0" '
        'data-ymax="{}" data-plot-left="{:.1f}" data-plot-right="{:.1f}" '
        'data-plot-top="{:.1f}" data-plot-bottom="{:.1f}">'.format(
            _WIDTH, _HEIGHT,
            _swap_escape(family), _swap_escape(bias), _swap_escape(status),
            _n(xmin), _n(xmax), _n(ymax),
            _LEFT, _RIGHT, _TOP, _BOTTOM,
        )
    ]
    _axis_frame(
        parts, xmin, xmax, ymax, "VGS (V)",
        "{} · Transfer & Bias Line ({})".format(
            result["case_id"], result["family_label"]
        ),
    )

    curve_d = " ".join(
        "{}{:.2f},{:.2f}".format(
            "M" if index == 0 else " L",
            _map(vgs, xmin, xmax, _LEFT, _RIGHT),
            _map(current, 0.0, ymax, _BOTTOM, _TOP),
        )
        for index, (vgs, current) in enumerate(points)
    )
    parts.append(
        '<path data-role="transfer-curve" data-model="{}" d="{}" fill="none" '
        'stroke="{}" stroke-width="3"/>'.format(
            "shockley" if family in ("jfet", "dmosfet") else "emosfet",
            curve_d,
            _COLORS["teal"],
        )
    )

    if line_clipped is not None:
        lx0, ly0, lx1, ly1 = line_clipped
        p0x = _map(lx0, xmin, xmax, _LEFT, _RIGHT)
        p0y = _map(ly0, 0.0, ymax, _BOTTOM, _TOP)
        p1x = _map(lx1, xmin, xmax, _LEFT, _RIGHT)
        p1y = _map(ly1, 0.0, ymax, _BOTTOM, _TOP)
        parts.append(
            '<path data-role="bias-line" data-formula="{}" '
            'data-x0="{}" data-y0="{}" data-x1="{}" data-y1="{}" '
            'd="M {:.2f} {:.2f} L {:.2f} {:.2f}" fill="none" '
            'stroke="{}" stroke-width="3"/>'.format(
                _swap_escape(formula), _n(lx0), _n(ly0), _n(lx1), _n(ly1),
                p0x, p0y, p1x, p1y, _COLORS["brown"],
            )
        )

    qx = _map(vgsq, xmin, xmax, _LEFT, _RIGHT)
    qy = _map(idq, 0.0, ymax, _BOTTOM, _TOP)
    parts.append(
        '<path d="M {:.2f} {:.2f} V {:.1f} M {:.1f} {:.2f} H {:.2f}" '
        'fill="none" stroke="#8095a2" stroke-width="1.4" stroke-dasharray="5 5"/>'.format(
            qx, qy, _BOTTOM, _LEFT, qy, qx
        )
    )
    if status == "CUTOFF":
        label = "Cutoff (VGS = {:.3g} V, ID ≈ 0 mA)".format(vgsq)
    else:
        label = "Q (VGS = {:.3g} V, ID = {:.3g} mA)".format(vgsq, idq)
    _marker(
        parts,
        status,
        qx,
        qy,
        [("data-q-vgs", _n(vgsq)), ("data-q-id", _n(idq))],
        label,
        _COLORS["navy"],
    )

    if family in ("jfet", "dmosfet"):
        legend = "Shockley transfer curve (JFET/d-MOSFET)"
    else:
        legend = "Square-law transfer curve (e-MOSFET)"
    parts.append(
        '<text x="{:.1f}" y="{:.1f}" font-size="12" fill="{}">{} · {}'
        '</text>'.format(
            _LEFT, _BOTTOM + 78, _COLORS["muted"],
            _swap_escape(legend), _swap_escape("Bias line: " + formula),
        )
    )
    if not model_valid:
        _warning_banner(parts, status)
    parts.append("</svg>")
    return "".join(parts)


def render_load_line_svg(result: dict) -> str:
    """Render the DC Drain Load Line (VDS vs ID) with Q as inline SVG."""
    inputs = result["inputs"]
    vdd = inputs["vdd"]
    rd = inputs["rd"]
    rs = inputs.get("rs", 0.0)
    total_r = rd + rs
    id_intercept = vdd / total_r
    vdsq = result["vdsq_v"]
    idq = result["idq_ma"]
    status = result["status"]
    model_valid = result["model_valid"]

    xmin = min(0.0, vdsq) * 1.05
    xmax = max(vdd, vdsq, 1e-9) * 1.05
    ymax = max(id_intercept, idq, 1e-9) * 1.15

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" '
        'role="img" aria-label="DC drain load line" '
        'data-role="load-line-chart" data-family="{}" data-bias="{}" '
        'data-status="{}" data-xmin="{}" data-xmax="{}" data-ymin="0" '
        'data-ymax="{}" data-plot-left="{:.1f}" data-plot-right="{:.1f}" '
        'data-plot-top="{:.1f}" data-plot-bottom="{:.1f}">'.format(
            _WIDTH, _HEIGHT,
            _swap_escape(result["family"]), _swap_escape(result["bias"]),
            _swap_escape(status), _n(xmin), _n(xmax), _n(ymax),
            _LEFT, _RIGHT, _TOP, _BOTTOM,
        )
    ]
    _axis_frame(
        parts, xmin, xmax, ymax, "VDS (V)",
        "{} · DC Drain Load Line ({})".format(
            result["case_id"], result["family_label"]
        ),
    )

    if xmin < 0.0 < xmax:
        zero_x = _map(0.0, xmin, xmax, _LEFT, _RIGHT)
        parts.append(
            '<line x1="{:.2f}" y1="{:.1f}" x2="{:.2f}" y2="{:.1f}" '
            'stroke="{}" stroke-width="1.4" stroke-dasharray="4 4"/>'.format(
                zero_x, _TOP, zero_x, _BOTTOM, _COLORS["axis"]
            )
        )

    line_clipped = _clip_segment(
        0.0, id_intercept, vdd, 0.0, xmin, xmax, 0.0, ymax
    )
    if line_clipped is not None:
        lx0, ly0, lx1, ly1 = line_clipped
        p0x = _map(lx0, xmin, xmax, _LEFT, _RIGHT)
        p0y = _map(ly0, 0.0, ymax, _BOTTOM, _TOP)
        p1x = _map(lx1, xmin, xmax, _LEFT, _RIGHT)
        p1y = _map(ly1, 0.0, ymax, _BOTTOM, _TOP)
        parts.append(
            '<path data-role="load-line" data-formula="ID=(VDD-VDS)/(RD+RS)" '
            'data-intercept-vds="{}" data-intercept-id="{}" '
            'd="M {:.2f} {:.2f} L {:.2f} {:.2f}" fill="none" '
            'stroke="{}" stroke-width="3"/>'.format(
                _n(vdd), _n(id_intercept), p0x, p0y, p1x, p1y, _COLORS["blue"]
            )
        )

    qx = _map(vdsq, xmin, xmax, _LEFT, _RIGHT)
    qy = _map(idq, 0.0, ymax, _BOTTOM, _TOP)
    parts.append(
        '<path d="M {:.2f} {:.2f} V {:.1f} M {:.1f} {:.2f} H {:.2f}" '
        'fill="none" stroke="#8095a2" stroke-width="1.4" stroke-dasharray="5 5"/>'.format(
            qx, qy, _BOTTOM, _LEFT, qy, qx
        )
    )
    if status == "CUTOFF":
        label = "Cutoff (VDS = {:.3g} V, ID ≈ 0 mA)".format(vdsq)
    else:
        label = "Q (VDS = {:.3g} V, ID = {:.3g} mA)".format(vdsq, idq)
    _marker(
        parts,
        status,
        qx,
        qy,
        [("data-q-vds", _n(vdsq)), ("data-q-id", _n(idq))],
        label,
        _COLORS["navy"],
    )

    parts.append(
        '<text x="{:.1f}" y="{:.1f}" font-size="12" fill="{}">Blue = '
        'VDS = {:g} - {:g} ID (RD+RS = {:g} kΩ)</text>'.format(
            _LEFT, _BOTTOM + 78, _COLORS["muted"], vdd, total_r, total_r
        )
    )
    if not model_valid:
        _warning_banner(parts, status)
    parts.append("</svg>")
    return "".join(parts)
