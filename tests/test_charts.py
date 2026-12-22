import re
import unittest

from src.bias_cases import CASES, analyze
from src.charts import render_load_line_svg, render_transfer_bias_svg

_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
_ATTR_RE = re.compile(r'([A-Za-z0-9_:-]+)="([^"]*)"')


def _tags(svg):
    result = []
    for match in _TAG_RE.finditer(svg):
        attrs = dict(_ATTR_RE.findall(match.group(0)))
        attrs["_tag"] = match.group(0)
        result.append(attrs)
    return result


def _by_role(svg, role):
    return [attrs for attrs in _tags(svg) if attrs.get("data-role") == role]


def _one_by_role(svg, role):
    matches = _by_role(svg, role)
    if len(matches) != 1:
        raise AssertionError(
            "expected exactly one data-role={!r}, found {}".format(role, len(matches))
        )
    return matches[0]


def _root(svg):
    tags = _tags(svg)
    return tags[0]


def _defaults(case_id, **overrides):
    values = dict(CASES[case_id]["defaults"])
    values.update(overrides)
    return values


class TransferChartTest(unittest.TestCase):
    def test_ee02_transfer_svg_has_curve_bias_and_q(self):
        result = analyze("EE02", CASES["EE02"]["defaults"])
        svg = render_transfer_bias_svg(result)
        self.assertIn("VGS (V)", svg)
        self.assertIn("ID (mA)", svg)
        self.assertEqual(_root(svg)["data-role"], "transfer-bias-chart")
        self.assertEqual(_one_by_role(svg, "transfer-curve")["data-model"], "shockley")
        bias = _one_by_role(svg, "bias-line")
        self.assertEqual(bias["data-formula"], "VGS=-ID*RS")
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vgs"]), -2.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 2.0, places=6)

    def test_ee02_q_marker_coordinates_match_plot_mapping(self):
        result = analyze("EE02", CASES["EE02"]["defaults"])
        svg = render_transfer_bias_svg(result)
        root = _root(svg)
        q = _one_by_role(svg, "qpoint")
        xmin = float(root["data-xmin"])
        xmax = float(root["data-xmax"])
        ymin = float(root["data-ymin"])
        ymax = float(root["data-ymax"])
        left = float(root["data-plot-left"])
        right = float(root["data-plot-right"])
        top = float(root["data-plot-top"])
        bottom = float(root["data-plot-bottom"])
        vgs = float(q["data-q-vgs"])
        id_ma = float(q["data-q-id"])
        expected_x = left + (vgs - xmin) / (xmax - xmin) * (right - left)
        expected_y = bottom - (id_ma - ymin) / (ymax - ymin) * (bottom - top)
        self.assertAlmostEqual(float(q["cx"]), expected_x, delta=0.5)
        self.assertAlmostEqual(float(q["cy"]), expected_y, delta=0.5)

    def test_ee07_emosfet_uses_square_law_and_fixed_bias(self):
        result = analyze("EE07", CASES["EE07"]["defaults"])
        svg = render_transfer_bias_svg(result)
        self.assertEqual(_one_by_role(svg, "transfer-curve")["data-model"], "emosfet")
        self.assertEqual(_one_by_role(svg, "bias-line")["data-formula"], "VGS=VG")
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vgs"]), 4.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 4.0, places=6)
        self.assertIn("Square-law", svg)

    def test_ee09_feedback_bias_formula_and_q(self):
        result = analyze("EE09", CASES["EE09"]["defaults"])
        svg = render_transfer_bias_svg(result)
        self.assertEqual(
            _one_by_role(svg, "bias-line")["data-formula"], "VGS=VDD-ID*RD"
        )
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vgs"]), 4.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 4.0, places=6)

    def test_ee04_dmosfet_positive_vgs_q_shown(self):
        result = analyze("EE04", CASES["EE04"]["defaults"])
        svg = render_transfer_bias_svg(result)
        self.assertEqual(_one_by_role(svg, "transfer-curve")["data-model"], "shockley")
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vgs"]), 1.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 12.5, places=6)
        self.assertGreater(float(_root(svg)["data-xmax"]), 1.0)

    def test_ee07_cutoff_is_marked_without_model_valid(self):
        result = analyze("EE07", _defaults("EE07", vg=1.0))
        svg = render_transfer_bias_svg(result)
        self.assertIn("CUTOFF", svg)
        self.assertEqual(len(_by_role(svg, "qpoint")), 0)
        cutoff = _one_by_role(svg, "cutoff-point")
        self.assertAlmostEqual(float(cutoff["data-q-vgs"]), 1.0, places=6)
        self.assertAlmostEqual(float(cutoff["data-q-id"]), 0.0, places=6)
        self.assertNotIn("MODEL_VALID", svg)

    def test_ee02_triode_warns_and_still_marks_computed_point(self):
        result = analyze("EE02", _defaults("EE02", vdd=6.0))
        svg = render_transfer_bias_svg(result)
        self.assertIn("TRIODE", svg)
        self.assertIn("WARNING", svg)
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vgs"]), -2.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 2.0, places=6)
        self.assertNotIn("MODEL_VALID", svg)

    def test_rs_change_moves_bias_line_and_q(self):
        svg1 = render_transfer_bias_svg(analyze("EE02", _defaults("EE02", rs=1.0)))
        svg2 = render_transfer_bias_svg(analyze("EE02", _defaults("EE02", rs=1.5)))
        self.assertNotEqual(_one_by_role(svg1, "bias-line")["d"], _one_by_role(svg2, "bias-line")["d"])
        q1 = _one_by_role(svg1, "qpoint")
        q2 = _one_by_role(svg2, "qpoint")
        self.assertNotAlmostEqual(float(q1["data-q-vgs"]), float(q2["data-q-vgs"]), places=3)
        self.assertNotAlmostEqual(float(q1["cx"]), float(q2["cx"]), places=2)

    def test_vt_change_moves_curve_and_q(self):
        svg1 = render_transfer_bias_svg(analyze("EE07", _defaults("EE07", vt=2.0)))
        svg2 = render_transfer_bias_svg(analyze("EE07", _defaults("EE07", vt=3.0)))
        self.assertNotEqual(
            _one_by_role(svg1, "transfer-curve")["d"],
            _one_by_role(svg2, "transfer-curve")["d"],
        )
        q1 = _one_by_role(svg1, "qpoint")
        q2 = _one_by_role(svg2, "qpoint")
        self.assertNotAlmostEqual(float(q1["data-q-id"]), float(q2["data-q-id"]), places=3)


class LoadLineChartTest(unittest.TestCase):
    def test_ee02_load_line_intercepts_and_q(self):
        result = analyze("EE02", CASES["EE02"]["defaults"])
        svg = render_load_line_svg(result)
        self.assertIn("VDS (V)", svg)
        self.assertIn("ID (mA)", svg)
        self.assertEqual(_root(svg)["data-role"], "load-line-chart")
        line = _one_by_role(svg, "load-line")
        self.assertAlmostEqual(float(line["data-intercept-vds"]), 15.0, places=6)
        self.assertAlmostEqual(float(line["data-intercept-id"]), 5.0, places=6)
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vds"]), 9.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 2.0, places=6)

    def test_load_line_q_coordinates_match_plot_mapping(self):
        result = analyze("EE02", CASES["EE02"]["defaults"])
        svg = render_load_line_svg(result)
        root = _root(svg)
        q = _one_by_role(svg, "qpoint")
        xmin = float(root["data-xmin"])
        xmax = float(root["data-xmax"])
        ymin = float(root["data-ymin"])
        ymax = float(root["data-ymax"])
        left = float(root["data-plot-left"])
        right = float(root["data-plot-right"])
        top = float(root["data-plot-top"])
        bottom = float(root["data-plot-bottom"])
        vds = float(q["data-q-vds"])
        id_ma = float(q["data-q-id"])
        expected_x = left + (vds - xmin) / (xmax - xmin) * (right - left)
        expected_y = bottom - (id_ma - ymin) / (ymax - ymin) * (bottom - top)
        self.assertAlmostEqual(float(q["cx"]), expected_x, delta=0.5)
        self.assertAlmostEqual(float(q["cy"]), expected_y, delta=0.5)

    def test_ee07_cutoff_marked_with_cutoff_point_no_model_valid(self):
        result = analyze("EE07", _defaults("EE07", vg=1.0))
        svg = render_load_line_svg(result)
        self.assertIn("CUTOFF", svg)
        self.assertNotIn("MODEL_VALID", svg)
        self.assertEqual(len(_by_role(svg, "qpoint")), 0)
        cutoff = _one_by_role(svg, "cutoff-point")
        self.assertAlmostEqual(float(cutoff["data-q-vds"]), 15.0, places=6)
        self.assertAlmostEqual(float(cutoff["data-q-id"]), 0.0, places=6)

    def test_ee02_triode_warning_not_model_valid(self):
        result = analyze("EE02", _defaults("EE02", vdd=6.0))
        svg = render_load_line_svg(result)
        self.assertIn("TRIODE", svg)
        self.assertIn("WARNING", svg)
        self.assertNotIn("MODEL_VALID", svg)
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vds"]), 0.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 2.0, places=6)

    def test_ee09_feedback_load_line_and_q(self):
        result = analyze("EE09", CASES["EE09"]["defaults"])
        svg = render_load_line_svg(result)
        line = _one_by_role(svg, "load-line")
        self.assertAlmostEqual(float(line["data-intercept-vds"]), 12.0, places=6)
        self.assertAlmostEqual(float(line["data-intercept-id"]), 6.0, places=6)
        q = _one_by_role(svg, "qpoint")
        self.assertAlmostEqual(float(q["data-q-vds"]), 4.0, places=6)
        self.assertAlmostEqual(float(q["data-q-id"]), 4.0, places=6)


class SeparateChartsTest(unittest.TestCase):
    def test_transfer_and_load_line_use_different_axes(self):
        result = analyze("EE02", CASES["EE02"]["defaults"])
        transfer = render_transfer_bias_svg(result)
        load = render_load_line_svg(result)
        self.assertNotIn("VDS (V)", transfer)
        self.assertNotIn("VGS (V)", load)
        self.assertNotIn("load-line", transfer)
        self.assertNotIn("transfer-curve", load)

    def test_svgs_include_units_and_markup_is_complete(self):
        result = analyze("EE03", CASES["EE03"]["defaults"])
        transfer = render_transfer_bias_svg(result)
        load = render_load_line_svg(result)
        for svg in (transfer, load):
            self.assertTrue(svg.startswith("<svg"))
            self.assertTrue(svg.endswith("</svg>"))
            self.assertIn("ID (mA)", svg)
        self.assertEqual(_one_by_role(transfer, "transfer-curve")["data-model"], "shockley")

    def test_load_line_includes_negative_vdsq_inside_plot_frame(self):
        for case_id, overrides, expected_vdsq in (
            ("EE04", {"vdd": 5.0, "rd": 0.5, "vg": 1.0}, -1.25),
            ("EE07", {"vdd": 5.0}, -3.0),
        ):
            with self.subTest(case_id=case_id):
                result = analyze(case_id, _defaults(case_id, **overrides))
                svg = render_load_line_svg(result)
                root = _root(svg)
                q = _one_by_role(svg, "qpoint")
                self.assertAlmostEqual(float(q["data-q-vds"]), expected_vdsq, places=6)
                xmin = float(root["data-xmin"])
                xmax = float(root["data-xmax"])
                left = float(root["data-plot-left"])
                right = float(root["data-plot-right"])
                self.assertLess(xmin, expected_vdsq)
                self.assertLess(expected_vdsq, xmax)
                self.assertGreaterEqual(float(q["cx"]), left)
                self.assertLessEqual(float(q["cx"]), right)

    def test_default_case_titles_and_marker_labels_fit_within_viewbox(self):
        text_re = re.compile(r'<text\b([^>]*)>([^<]*)</text>')
        for case_id in CASES:
            result = analyze(case_id, CASES[case_id]["defaults"])
            for chart_name, svg in (
                ("transfer", render_transfer_bias_svg(result)),
                ("load", render_load_line_svg(result)),
            ):
                with self.subTest(case_id=case_id, chart=chart_name):
                    for attr_str, content in text_re.findall(svg):
                        attrs = dict(_ATTR_RE.findall(attr_str))
                        x = float(attrs["x"])
                        fs = float(attrs.get("font-size", "12"))
                        est_w = len(content) * fs * 0.56
                        anchor = attrs.get("text-anchor", "start")
                        if anchor == "start":
                            left_edge, right_edge = x, x + est_w
                        elif anchor == "end":
                            left_edge, right_edge = x - est_w, x
                        else:
                            left_edge, right_edge = x - est_w / 2.0, x + est_w / 2.0
                        self.assertGreaterEqual(left_edge, -1.0, content)
                        self.assertLessEqual(right_edge, 640.0, content)

    def test_warning_banner_does_not_overlap_ticks_or_legend(self):
        text_re = re.compile(r'<text\b([^>]*)>([^<]*)</text>')
        for case_id, overrides, needle in (
            ("EE07", {"vg": 1.0}, "CUTOFF"),
            ("EE02", {"vdd": 6.0}, "WARNING: TRIODE"),
        ):
            result = analyze(case_id, _defaults(case_id, **overrides))
            for chart_name, svg in (
                ("transfer", render_transfer_bias_svg(result)),
                ("load", render_load_line_svg(result)),
            ):
                with self.subTest(case_id=case_id, chart=chart_name):
                    bottom = float(_root(svg)["data-plot-bottom"])
                    tick_ys = []
                    warn_y = None
                    for attr_str, content in text_re.findall(svg):
                        attrs = dict(_ATTR_RE.findall(attr_str))
                        y = float(attrs["y"])
                        if needle in content and y > bottom:
                            warn_y = y
                        elif attrs.get("text-anchor") == "middle" and y > bottom:
                            tick_ys.append(y)
                    self.assertIsNotNone(warn_y)
                    self.assertTrue(tick_ys)
                    self.assertGreaterEqual(warn_y - max(tick_ys), 24.0)


if __name__ == "__main__":
    unittest.main()
