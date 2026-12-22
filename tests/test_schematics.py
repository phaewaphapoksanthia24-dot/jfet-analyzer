import re
import unittest

from src.bias_cases import CASES, analyze
from src.schematics import render_schematic

_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
_ATTR_RE = re.compile(r'([A-Za-z0-9_:-]+)="([^"]*)"')


def _tags(svg):
    result = []
    for match in _TAG_RE.finditer(svg):
        attrs = dict(_ATTR_RE.findall(match.group(0)))
        result.append(attrs)
    return result


def _with_attr(svg, name, value=None):
    matches = []
    for attrs in _tags(svg):
        if name in attrs and (value is None or attrs[name] == value):
            matches.append(attrs)
    return matches


def _components(svg):
    return {
        attrs["data-component"]: attrs
        for attrs in _tags(svg)
        if "data-component" in attrs
    }


class CoverageTest(unittest.TestCase):
    def test_all_nine_cases_render_schematic_metadata_and_components(self):
        expected = {
            "EE01": ("jfet", "fixed", {"RD", "VG"}),
            "EE02": ("jfet", "self", {"RD", "RS", "RG"}),
            "EE03": ("jfet", "divider", {"R1", "R2", "RD", "RS"}),
            "EE04": ("dmosfet", "fixed", {"RD", "VG"}),
            "EE05": ("dmosfet", "self", {"RD", "RS", "RG"}),
            "EE06": ("dmosfet", "divider", {"R1", "R2", "RD", "RS"}),
            "EE07": ("emosfet", "fixed", {"RD", "VG"}),
            "EE08": ("emosfet", "divider", {"R1", "R2", "RD", "RS"}),
            "EE09": ("emosfet", "feedback", {"RD", "RG"}),
        }
        for case_id, (family, bias, component_names) in expected.items():
            with self.subTest(case_id=case_id):
                result = analyze(case_id, CASES[case_id]["defaults"])
                svg = render_schematic(result)
                self.assertTrue(svg.startswith("<svg"))
                self.assertTrue(svg.endswith("</svg>"))
                root = _with_attr(svg, "data-role", "schematic")
                self.assertEqual(len(root), 1)
                self.assertEqual(root[0]["data-family"], family)
                self.assertEqual(root[0]["data-bias"], bias)
                self.assertEqual(set(_components(svg)), component_names)

    def test_component_values_come_from_case_inputs(self):
        result = analyze("EE03", CASES["EE03"]["defaults"])
        svg = render_schematic(result)
        comps = _components(svg)
        self.assertEqual(comps["R1"]["data-value"], "400")
        self.assertEqual(comps["R2"]["data-value"], "100")
        self.assertEqual(comps["RD"]["data-value"], "1")
        self.assertEqual(comps["RS"]["data-value"], "1")
        self.assertIn("R1 = 400 kΩ", svg)
        self.assertIn("R2 = 100 kΩ", svg)

    def test_component_values_change_with_inputs(self):
        result = analyze("EE02", dict(CASES["EE02"]["defaults"], rs=1.5, rd=3.0))
        svg = render_schematic(result)
        comps = _components(svg)
        self.assertEqual(comps["RS"]["data-value"], "1.5")
        self.assertEqual(comps["RD"]["data-value"], "3")
        self.assertIn("RS = 1.5 kΩ", svg)


class DeviceSymbolTest(unittest.TestCase):
    def test_jfet_symbol_has_gate_arrow_not_mosfet_insulated_gate(self):
        svg = render_schematic(
            analyze("EE01", CASES["EE01"]["defaults"])
        )
        features = {attrs["data-feature"] for attrs in _tags(svg) if "data-feature" in attrs}
        self.assertIn("jfet-gate-arrow", features)
        self.assertNotIn("insulated-gate", features)
        self.assertNotIn("continuous-channel", features)
        self.assertNotIn("broken-channel", features)
        self.assertEqual(
            _with_attr(svg, "data-role", "device")[0]["data-family"], "jfet"
        )

    def test_dmosfet_symbol_has_insulated_gate_and_continuous_channel(self):
        svg = render_schematic(
            analyze("EE04", CASES["EE04"]["defaults"])
        )
        features = {attrs["data-feature"] for attrs in _tags(svg) if "data-feature" in attrs}
        self.assertIn("insulated-gate", features)
        self.assertIn("continuous-channel", features)
        self.assertNotIn("broken-channel", features)
        self.assertNotIn("jfet-gate-arrow", features)

    def test_emosfet_symbol_has_insulated_gate_and_broken_channel(self):
        svg = render_schematic(
            analyze("EE07", CASES["EE07"]["defaults"])
        )
        features = {attrs["data-feature"] for attrs in _tags(svg) if "data-feature" in attrs}
        self.assertIn("insulated-gate", features)
        self.assertIn("broken-channel", features)
        self.assertNotIn("continuous-channel", features)
        self.assertNotIn("jfet-gate-arrow", features)


class BiasWiringTest(unittest.TestCase):
    def test_self_bias_has_gate_resistor_to_ground_with_ideal_note(self):
        svg = render_schematic(
            analyze("EE02", CASES["EE02"]["defaults"])
        )
        self.assertIn("IG≈0", svg)
        self.assertIn("RG", _components(svg))
        self.assertNotIn("data-component=\"R1\"", svg)
        self.assertNotIn("data-component=\"R2\"", svg)

    def test_feedback_has_drain_to_gate_connection_and_rg_note(self):
        svg = render_schematic(
            analyze("EE09", CASES["EE09"]["defaults"])
        )
        self.assertEqual(len(_with_attr(svg, "data-connection", "drain-gate")), 1)
        self.assertIn("RG", _components(svg))
        self.assertEqual(_components(svg)["RG"]["data-value"], "10000")
        self.assertIn("IG≈0", svg)
        self.assertNotIn("data-component=\"RS\"", svg)

    def test_fixed_bias_has_gate_bias_source_not_divider(self):
        svg = render_schematic(
            analyze("EE07", CASES["EE07"]["defaults"])
        )
        comps = _components(svg)
        self.assertEqual(comps["VG"]["data-value"], "4")
        self.assertIn("VG = 4 V", svg)
        self.assertNotIn("data-component=\"R1\"", svg)
        self.assertNotIn("data-component=\"RG\"", svg)

    def test_divider_feedback_and_self_wiring_are_distinct(self):
        divider = render_schematic(analyze("EE03", CASES["EE03"]["defaults"]))
        feedback = render_schematic(analyze("EE09", CASES["EE09"]["defaults"]))
        self.assertIn('data-bias="divider"', divider)
        self.assertNotIn('data-connection="drain-gate"', divider)
        self.assertIn('data-bias="feedback"', feedback)
        self.assertNotIn("data-component=\"R1\"", feedback)

    def test_rd_is_not_duplicated(self):
        for case_id in ("EE01", "EE02", "EE09"):
            with self.subTest(case_id=case_id):
                svg = render_schematic(analyze(case_id, CASES[case_id]["defaults"]))
                self.assertEqual(svg.count('<rect x="434" y="80"'), 1)
                self.assertEqual(svg.count("RD = "), 1)

    def test_nchannel_mosfet_arrows_point_inward_toward_channel(self):
        for case_id in ("EE04", "EE07"):
            with self.subTest(case_id=case_id):
                svg = render_schematic(analyze(case_id, CASES[case_id]["defaults"]))
                self.assertIn('points="459,282 459,294 448,288"', svg)
                self.assertNotIn('points="447,294 447,282 458,288"', svg)

    def test_fixed_bias_source_polarity_matches_vg_sign(self):
        neg = render_schematic(analyze("EE01", CASES["EE01"]["defaults"]))
        self.assertIn('<text x="232" y="236" text-anchor="middle" font-size="13" fill="#17344b">−</text>', neg)
        self.assertIn('<text x="232" y="252" text-anchor="middle" font-size="13" fill="#17344b">+</text>', neg)

        pos = render_schematic(analyze("EE04", CASES["EE04"]["defaults"]))
        self.assertIn('<text x="232" y="236" text-anchor="middle" font-size="13" fill="#17344b">+</text>', pos)
        self.assertIn('<text x="232" y="252" text-anchor="middle" font-size="13" fill="#17344b">−</text>', pos)


if __name__ == "__main__":
    unittest.main()
