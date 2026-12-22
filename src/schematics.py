"""Inline SVG schematics for the nine FET bias cases (Lab 06).

The device symbols distinguish JFET, depletion MOSFET and enhancement MOSFET,
and component placement follows the bias equations used by the solver.
"""

from html import escape

_INK = "#17344b"
_NAVY = "#103658"
_TEAL = "#087d66"
_MUTED = "#486275"
_WIRE = "#46657a"
_LINE = "#ccdce5"


def _e(text):
    return escape(str(text), quote=True)


def _fmt(value):
    return "{:g}".format(float(value))


def _component(name, value, body):
    if value is None:
        return '<g data-component="{}">{}</g>'.format(_e(name), body)
    return '<g data-component="{}" data-value="{}">{}</g>'.format(
        _e(name), _e(_fmt(value)), body
    )


def _vertical_resistor(x, y, label, name, value):
    body = (
        '<line x1="{x}" y1="{y}" x2="{x}" y2="{y1}" stroke="{w}" stroke-width="2"/>'
        '<rect x="{rx}" y="{y1}" width="32" height="54" rx="3" '
        'fill="#ffffff" stroke="{ink}" stroke-width="2.2"/>'
        '<line x1="{x}" y1="{y2}" x2="{x}" y2="{y3}" stroke="{w}" stroke-width="2"/>'
        '<text x="{lx}" y="{ly}" font-size="13" fill="{muted}">{label}</text>'
    ).format(
        x=x,
        y=y,
        y1=y + 14,
        rx=x - 16,
        y2=y + 68,
        y3=y + 88,
        w=_WIRE,
        ink=_INK,
        lx=x + 24,
        ly=y + 48,
        muted=_MUTED,
        label=_e(label),
    )
    return _component(name, value, body)


def _device_symbol(family):
    parts = ['<g data-role="device" data-family="{}">'.format(_e(family))]
    if family == "jfet":
        parts.append(
            '<line x1="450" y1="190" x2="450" y2="290" stroke="{ink}" '
            'stroke-width="4"/>'.format(ink=_INK)
        )
        parts.append(
            '<line x1="450" y1="180" x2="450" y2="190" stroke="{w}" '
            'stroke-width="2"/>'.format(w=_WIRE)
        )
        parts.append(
            '<line x1="450" y1="290" x2="450" y2="300" stroke="{w}" '
            'stroke-width="2"/>'.format(w=_WIRE)
        )
        parts.append(
            '<line x1="350" y1="240" x2="450" y2="240" stroke="{w}" '
            'stroke-width="2"/>'.format(w=_WIRE)
        )
        parts.append(
            '<g data-feature="jfet-gate-arrow">'
            '<polygon points="424,231 442,240 424,249" fill="{ink}"/>'
            "</g>".format(ink=_INK)
        )
    elif family == "dmosfet":
        parts.append(
            '<line x1="450" y1="180" x2="450" y2="190" stroke="{w}" '
            'stroke-width="2"/>'
            '<line x1="450" y1="290" x2="450" y2="300" stroke="{w}" '
            'stroke-width="2"/>'.format(w=_WIRE)
        )
        parts.append(
            '<g data-feature="insulated-gate">'
            '<line x1="350" y1="240" x2="428" y2="240" stroke="{w}" stroke-width="2"/>'
            '<line x1="428" y1="212" x2="428" y2="268" stroke="{ink}" '
            'stroke-width="3"/>'
            "</g>".format(w=_WIRE, ink=_INK)
        )
        parts.append(
            '<g data-feature="continuous-channel">'
            '<line x1="450" y1="190" x2="450" y2="290" stroke="{ink}" '
            'stroke-width="4"/>'
            "</g>".format(ink=_INK)
        )
        parts.append(
            '<polygon points="447,294 447,282 458,288" fill="{ink}"/>'.format(
                ink=_INK
            )
        )
    else:
        parts.append(
            '<line x1="450" y1="180" x2="450" y2="190" stroke="{w}" '
            'stroke-width="2"/>'
            '<line x1="450" y1="290" x2="450" y2="300" stroke="{w}" '
            'stroke-width="2"/>'.format(w=_WIRE)
        )
        parts.append(
            '<g data-feature="insulated-gate">'
            '<line x1="350" y1="240" x2="428" y2="240" stroke="{w}" stroke-width="2"/>'
            '<line x1="428" y1="212" x2="428" y2="268" stroke="{ink}" '
            'stroke-width="3"/>'
            "</g>".format(w=_WIRE, ink=_INK)
        )
        parts.append(
            '<g data-feature="broken-channel">'
            '<line x1="450" y1="190" x2="450" y2="212" stroke="{ink}" stroke-width="4"/>'
            '<line x1="450" y1="229" x2="450" y2="251" stroke="{ink}" stroke-width="4"/>'
            '<line x1="450" y1="268" x2="450" y2="290" stroke="{ink}" stroke-width="4"/>'
            "</g>".format(ink=_INK)
        )
        parts.append(
            '<polygon points="447,294 447,282 458,288" fill="{ink}"/>'.format(
                ink=_INK
            )
        )
    parts.append(
        '<text x="463" y="220" font-size="12" fill="{muted}">D</text>'
        '<text x="463" y="308" font-size="12" fill="{muted}">S</text>'
        '<text x="334" y="232" font-size="12" fill="{muted}">G</text>'.format(
            muted=_MUTED
        )
    )
    parts.append("</g>")
    return "".join(parts)


def render_schematic(result: dict) -> str:
    """Render an inline SVG schematic matching family + bias + input values."""
    family = result["family"]
    bias = result["bias"]
    inputs = result["inputs"]
    vdd = inputs["vdd"]
    rd = inputs["rd"]
    rs = inputs.get("rs", 0.0)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 440" '
        'role="img" aria-label="Circuit schematic" data-role="schematic" '
        'data-family="{}" data-bias="{}">'.format(
            _e(family), _e(bias)
        ),
        '<rect x="0" y="0" width="760" height="440" fill="#fbfdff"/>',
        '<text x="24" y="25" font-size="16" font-weight="700" fill="{}">'
        '{} · {}</text>'.format(
            _NAVY, _e(result["title"]), _e("Circuit Schematic")
        ),
    ]

    # Supply rail and ground rail.
    parts.append(
        '<line x1="80" y1="52" x2="680" y2="52" stroke="{ink}" '
        'stroke-width="2.4"/>'.format(ink=_INK)
    )
    parts.append(
        '<circle cx="80" cy="52" r="4" fill="{ink}"/>'
        '<text x="94" y="42" font-size="13" font-weight="700" fill="{navy}">'
        'VDD = {vdd} V</text>'.format(
            ink=_INK, navy=_NAVY, vdd=_e(_fmt(vdd))
        )
    )
    parts.append(
        '<line x1="80" y1="400" x2="680" y2="400" stroke="{ink}" '
        'stroke-width="2.4"/>'
        '<line x1="450" y1="400" x2="450" y2="412" stroke="{ink}" stroke-width="2"/>'
        '<line x1="438" y1="412" x2="462" y2="412" stroke="{ink}" stroke-width="2"/>'
        '<line x1="443" y1="418" x2="457" y2="418" stroke="{ink}" stroke-width="2"/>'
        '<text x="470" y="414" font-size="12" fill="{muted}">GND</text>'.format(
            ink=_INK, muted=_MUTED
        )
    )

    # Drain resistor from VDD to drain node.
    parts.append(
        '<line x1="450" y1="52" x2="450" y2="80" stroke="{w}" stroke-width="2"/>'
        '<rect x="434" y="80" width="32" height="54" rx="3" fill="#fff" '
        'stroke="{ink}" stroke-width="2.2"/>'
        '<line x1="450" y1="134" x2="450" y2="180" stroke="{w}" stroke-width="2"/>'
        '<text x="474" y="112" font-size="13" fill="{muted}">RD = {rd} kΩ</text>'.format(
            w=_WIRE, ink=_INK, muted=_MUTED, rd=_e(_fmt(rd))
        )
    )
    parts.append(_component(
        "RD",
        rd,
        '<rect x="434" y="80" width="32" height="54" rx="3" fill="#fff" '
        'stroke="{ink}" stroke-width="2.2"/>'
        '<text x="474" y="112" font-size="13" fill="{muted}">RD = {rd} kΩ</text>'.format(
            ink=_INK, muted=_MUTED, rd=_e(_fmt(rd))
        ),
    ))

    # Source branch.
    if bias in ("self", "divider") and rs > 0:
        body = (
            '<line x1="450" y1="300" x2="450" y2="315" stroke="{w}" stroke-width="2"/>'
            '<rect x="434" y="315" width="32" height="50" rx="3" fill="#fff" '
            'stroke="{ink}" stroke-width="2.2"/>'
            '<line x1="450" y1="365" x2="450" y2="400" stroke="{w}" stroke-width="2"/>'
            '<text x="474" y="345" font-size="13" fill="{muted}">RS = {rs} kΩ</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED, rs=_e(_fmt(rs)))
        parts.append(_component("RS", rs, body))
    elif bias in ("self", "divider"):
        body = (
            '<line x1="450" y1="300" x2="450" y2="400" stroke="{w}" stroke-width="2"/>'
            '<text x="474" y="345" font-size="13" fill="{muted}">RS = 0 kΩ</text>'
        ).format(w=_WIRE, muted=_MUTED)
        parts.append(_component("RS", rs, body))
    else:
        parts.append(
            '<line x1="450" y1="300" x2="450" y2="400" stroke="{w}" '
            'stroke-width="2"/>'
            '<text x="474" y="345" font-size="13" fill="{muted}">RS = 0 (source grounded)</text>'.format(
                w=_WIRE, muted=_MUTED
            )
        )

    # Gate/bias network.
    if bias == "fixed":
        vg = inputs["vg"]
        body = (
            '<line x1="350" y1="240" x2="252" y2="240" stroke="{w}" stroke-width="2"/>'
            '<circle cx="232" cy="240" r="20" fill="#fff" stroke="{ink}" stroke-width="2.2"/>'
            '<text x="232" y="236" text-anchor="middle" font-size="13" fill="{ink}">+</text>'
            '<text x="232" y="252" text-anchor="middle" font-size="13" fill="{ink}">−</text>'
            '<line x1="232" y1="260" x2="232" y2="400" stroke="{w}" stroke-width="2"/>'
            '<text x="232" y="216" text-anchor="middle" font-size="13" fill="{muted}">'
            'VG = {vg} V</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED, vg=_e(_fmt(vg)))
        parts.append(_component("VG", vg, body))
    elif bias == "self":
        body = (
            '<line x1="350" y1="240" x2="230" y2="240" stroke="{w}" stroke-width="2"/>'
            '<line x1="230" y1="240" x2="230" y2="268" stroke="{w}" stroke-width="2"/>'
            '<rect x="214" y="268" width="32" height="52" rx="3" fill="#fff" '
            'stroke="{ink}" stroke-width="2.2"/>'
            '<line x1="230" y1="320" x2="230" y2="400" stroke="{w}" stroke-width="2"/>'
            '<text x="204" y="298" text-anchor="end" font-size="13" fill="{muted}">'
            'RG (IG≈0)</text>'
            '<text x="230" y="226" text-anchor="middle" font-size="12" fill="{muted}">'
            'VG ≈ 0 V</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED)
        parts.append(_component("RG", None, body))
    elif bias == "divider":
        r1 = inputs["r1"]
        r2 = inputs["r2"]
        # R1 from VDD rail to gate node.
        body_r1 = (
            '<line x1="250" y1="52" x2="250" y2="90" stroke="{w}" stroke-width="2"/>'
            '<rect x="234" y="90" width="32" height="54" rx="3" fill="#fff" '
            'stroke="{ink}" stroke-width="2.2"/>'
            '<line x1="250" y1="144" x2="250" y2="240" stroke="{w}" stroke-width="2"/>'
            '<text x="274" y="122" font-size="13" fill="{muted}">R1 = {r1} kΩ</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED, r1=_e(_fmt(r1)))
        parts.append(_component("R1", r1, body_r1))
        # R2 from gate node to ground.
        body_r2 = (
            '<line x1="250" y1="240" x2="250" y2="278" stroke="{w}" stroke-width="2"/>'
            '<rect x="234" y="278" width="32" height="54" rx="3" fill="#fff" '
            'stroke="{ink}" stroke-width="2.2"/>'
            '<line x1="250" y1="332" x2="250" y2="400" stroke="{w}" stroke-width="2"/>'
            '<text x="274" y="310" font-size="13" fill="{muted}">R2 = {r2} kΩ</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED, r2=_e(_fmt(r2)))
        parts.append(_component("R2", r2, body_r2))
        parts.append(
            '<line x1="250" y1="240" x2="350" y2="240" stroke="{w}" stroke-width="2"/>'
            '<text x="250" y="226" text-anchor="middle" font-size="12" fill="{muted}">'
            'VG = {vg} V</text>'.format(
                w=_WIRE, muted=_MUTED, vg=_e(_fmt(result["vg_v"]))
            )
        )
    else:  # feedback
        rg = inputs["rg"]
        body = (
            '<line x1="350" y1="240" x2="260" y2="240" stroke="{w}" stroke-width="2"/>'
            '<line x1="260" y1="240" x2="260" y2="180" stroke="{w}" stroke-width="2"/>'
            '<line x1="260" y1="180" x2="310" y2="180" stroke="{w}" stroke-width="2"/>'
            '<rect x="310" y="164" width="60" height="32" rx="3" fill="#fff" '
            'stroke="{ink}" stroke-width="2.2"/>'
            '<line x1="370" y1="180" x2="450" y2="180" stroke="{w}" stroke-width="2"/>'
            '<text x="340" y="150" text-anchor="middle" font-size="13" fill="{muted}">'
            'RG = {rg} kΩ (IG≈0)</text>'
            '<text x="260" y="230" text-anchor="end" font-size="12" fill="{muted}">'
            'VG = VD</text>'
        ).format(w=_WIRE, ink=_INK, muted=_MUTED, rg=_e(_fmt(rg)))
        parts.append(_component("RG", rg, body))
        parts.append(
            '<path data-connection="drain-gate" d="M 350 240 H 260 V 180 H 310" '
            'fill="none" stroke="none"/>'
        )

    # Device and node labels.
    parts.append(_device_symbol(family))
    parts.append(
        '<text x="450" y="190" text-anchor="end" dx="-8" font-size="12" '
        'fill="{muted}">VD</text>'.format(muted=_MUTED)
    )
    parts.append(
        '<text x="450" y="300" text-anchor="end" dx="-8" font-size="12" '
        'fill="{muted}">VS</text>'.format(muted=_MUTED)
    )
    parts.append(
        '<text x="510" y="240" font-size="14" font-weight="700" fill="{navy}">{}</text>'.format(
            _e(result["family_label"]), navy=_NAVY
        )
    )
    parts.append(
        '<text x="24" y="432" font-size="12" fill="{}">'
        'Schematic is drawn from the selected device, bias method and current input values.'
        '</text>'.format(_MUTED)
    )
    parts.append("</svg>")
    return "".join(parts)
