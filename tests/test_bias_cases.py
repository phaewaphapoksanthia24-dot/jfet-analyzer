import unittest

from src.bias_cases import CASE_ORDER, CASES, INPUT_SPECS, analyze
from src.errors import InputError


def defaults_with(case_id, **overrides):
    values = dict(CASES[case_id]["defaults"])
    values.update(overrides)
    return values


class EECasesTest(unittest.TestCase):
    def assert_case(self, case_id, idq, vgsq, vdsq, **extra):
        result = analyze(case_id, CASES[case_id]["defaults"])
        self.assertAlmostEqual(result["idq_ma"], idq, places=3)
        self.assertAlmostEqual(result["vgsq_v"], vgsq, places=3)
        self.assertAlmostEqual(result["vdsq_v"], vdsq, places=3)
        self.assertEqual(result["region"], "SATURATION")
        self.assertEqual(result["status"], "SATURATION")
        self.assertTrue(result["valid"])
        self.assertTrue(result["model_valid"])
        self.assertEqual(result["messages"], [])
        for key, expected in extra.items():
            self.assertAlmostEqual(result[key], expected, places=3)
        return result

    def test_case_order_and_metadata_cover_ee01_to_ee09(self):
        self.assertEqual(CASE_ORDER, [f"EE{i:02d}" for i in range(1, 10)])
        self.assertEqual(sorted(CASES), CASE_ORDER)
        expected_family_bias = {
            "EE01": ("jfet", "fixed"),
            "EE02": ("jfet", "self"),
            "EE03": ("jfet", "divider"),
            "EE04": ("dmosfet", "fixed"),
            "EE05": ("dmosfet", "self"),
            "EE06": ("dmosfet", "divider"),
            "EE07": ("emosfet", "fixed"),
            "EE08": ("emosfet", "divider"),
            "EE09": ("emosfet", "feedback"),
        }
        for case_id, (family, bias) in expected_family_bias.items():
            with self.subTest(case_id=case_id):
                meta = CASES[case_id]
                self.assertEqual(meta["case_id"], case_id)
                self.assertEqual(meta["family"], family)
                self.assertEqual(meta["bias"], bias)
                self.assertTrue(meta["title"])
                self.assertIn("family_label", meta)
                self.assertIn("bias_label", meta)
                self.assertIn("notes", meta)
                self.assertEqual(set(meta["defaults"]), set(meta["inputs"]))
        for key in INPUT_SPECS:
            self.assertIn("label", INPUT_SPECS[key])
            self.assertIn("unit", INPUT_SPECS[key])
            self.assertIn("help", INPUT_SPECS[key])

    def test_ee01_jfet_fixed(self):
        r = self.assert_case(
            "EE01", 2.0, -2.0, 11.0, vg_v=-2.0, vs_v=0.0, vd_v=11.0
        )
        self.assertEqual(r["family"], "jfet")
        self.assertEqual(r["bias"], "fixed")

    def test_ee02_jfet_self(self):
        r = self.assert_case(
            "EE02", 2.0, -2.0, 9.0, vg_v=0.0, vs_v=2.0, vd_v=11.0
        )
        self.assertIn("Shockley", " ".join(step["formula"] for step in r["steps"]))

    def test_ee03_jfet_divider(self):
        r = self.assert_case(
            "EE03", 4.127, -1.127, 6.746, vg_v=3.0, vs_v=4.127, vd_v=10.873
        )
        self.assertAlmostEqual(r["vgsq_v"], r["vg_v"] - r["vs_v"], places=6)

    def test_ee04_dmosfet_fixed_positive_vgs(self):
        r = self.assert_case(
            "EE04", 12.5, 1.0, 8.75, vg_v=1.0, vs_v=0.0, vd_v=8.75
        )
        self.assertEqual(r["family"], "dmosfet")

    def test_ee05_dmosfet_self(self):
        r = self.assert_case("EE05", 2.0, -2.0, 9.0, vg_v=0.0, vs_v=2.0, vd_v=11.0)
        self.assertEqual(r["family"], "dmosfet")

    def test_ee06_dmosfet_divider(self):
        r = self.assert_case(
            "EE06", 11.266, 0.747, 7.114, vg_v=3.0, vs_v=2.253, vd_v=9.367
        )
        self.assertEqual(r["family"], "dmosfet")

    def test_ee07_emosfet_fixed(self):
        r = self.assert_case("EE07", 4.0, 4.0, 7.0, vg_v=4.0, vs_v=0.0, vd_v=7.0)
        self.assertEqual(r["family"], "emosfet")

    def test_ee08_emosfet_divider_selects_physical_root(self):
        r = self.assert_case("EE08", 2.0, 4.0, 10.0, vg_v=5.0, vs_v=1.0, vd_v=11.0)
        self.assertLess(r["idq_ma"], 10.0)  # not the 18 mA false root

    def test_ee09_emosfet_feedback_selects_physical_root(self):
        r = self.assert_case(
            "EE09", 4.0, 4.0, 4.0, vg_v=4.0, vs_v=0.0, vd_v=4.0
        )
        self.assertLess(r["idq_ma"], 5.0)  # not the 6.25 mA false root

    def test_steps_have_formula_and_substitution(self):
        r = analyze("EE02", CASES["EE02"]["defaults"])
        self.assertGreaterEqual(len(r["steps"]), 3)
        for step in r["steps"]:
            for key in ("name", "formula", "substitution", "result"):
                self.assertIn(key, step)
                self.assertTrue(step[key])


class RegionAndLimitTest(unittest.TestCase):
    def test_ee02_low_vdd_is_triode_warning(self):
        r = analyze("EE02", defaults_with("EE02", vdd=6.0))
        self.assertEqual(r["region"], "TRIODE")
        self.assertEqual(r["status"], "TRIODE")
        self.assertFalse(r["valid"])
        self.assertFalse(r["model_valid"])
        self.assertTrue(any("WARNING" in message for message in r["messages"]))
        self.assertAlmostEqual(r["vdsq_v"], 0.0, places=6)

    def test_ee07_below_threshold_is_cutoff_warning(self):
        r = analyze("EE07", defaults_with("EE07", vg=1.0))
        self.assertEqual(r["region"], "CUTOFF")
        self.assertEqual(r["status"], "CUTOFF")
        self.assertFalse(r["model_valid"])
        self.assertAlmostEqual(r["idq_ma"], 0.0, places=9)
        self.assertAlmostEqual(r["vgsq_v"], 1.0, places=9)
        self.assertAlmostEqual(r["vdsq_v"], 15.0, places=6)
        self.assertTrue(any("WARNING" in message for message in r["messages"]))

    def test_ee01_jfet_positive_vg_is_invalid(self):
        with self.assertRaises(InputError):
            analyze("EE01", defaults_with("EE01", vg=1.0))

    def test_ee04_dmosfet_positive_vg_is_valid(self):
        r = analyze("EE04", defaults_with("EE04", vg=1.0))
        self.assertTrue(r["model_valid"])
        self.assertAlmostEqual(r["idq_ma"], 12.5, places=6)

    def test_ee09_rg_has_no_ideal_dc_effect(self):
        r1 = analyze("EE09", defaults_with("EE09", rg=10000.0))
        r2 = analyze("EE09", defaults_with("EE09", rg=100.0))
        for key in ("idq_ma", "vgsq_v", "vdsq_v"):
            self.assertAlmostEqual(r1[key], r2[key], places=9)


class ValidationTest(unittest.TestCase):
    def test_unknown_case_rejected(self):
        with self.assertRaises(InputError):
            analyze("EE99", {})

    def test_invalid_numeric_values_rejected(self):
        checks = [
            ("EE02", {"vdd": 0.0}),
            ("EE02", {"vdd": -1.0}),
            ("EE02", {"rd": -1.0}),
            ("EE02", {"rd": 0.0, "rs": 0.0}),
            ("EE02", {"rs": 0.0}),
            ("EE02", {"vp": 4.0}),
            ("EE02", {"idss": 0.0}),
            ("EE03", {"r1": 0.0}),
            ("EE03", {"r2": 0.0}),
            ("EE07", {"vt": 0.0}),
            ("EE07", {"vt": -1.0}),
            ("EE07", {"k": 0.0}),
            ("EE07", {"k": -1.0}),
            ("EE09", {"rd": 0.0}),
            ("EE09", {"rg": 0.0}),
            ("EE09", {"rg": -10.0}),
        ]
        for case_id, overrides in checks:
            with self.subTest(case_id=case_id, overrides=overrides):
                with self.assertRaises(InputError):
                    analyze(case_id, defaults_with(case_id, **overrides))

    def test_non_finite_and_empty_inputs_rejected(self):
        for bad in (float("nan"), float("inf"), float("-inf"), "", "abc", None):
            with self.subTest(bad=bad):
                with self.assertRaises(InputError):
                    analyze("EE02", defaults_with("EE02", vdd=bad))

    def test_missing_input_rejected(self):
        values = defaults_with("EE02")
        del values["rs"]
        with self.assertRaises(InputError):
            analyze("EE02", values)

    def test_string_inputs_are_parsed(self):
        values = {key: str(value) for key, value in defaults_with("EE02").items()}
        r = analyze("EE02", values)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)

    def test_extreme_finite_inputs_causing_overflow_are_rejected(self):
        with self.assertRaises(InputError):
            analyze("EE02", defaults_with("EE02", rd=1e308))
        with self.assertRaises(InputError):
            analyze("EE03", defaults_with("EE03", r1=1e308, r2=1e308))


class SensitivityTest(unittest.TestCase):
    def test_ee02_rs_change_moves_qpoint_and_satisfies_equations(self):
        r1 = analyze("EE02", CASE_DEFAULTS_EE02)
        r2 = analyze("EE02", defaults_with("EE02", rs=1.5))
        self.assertAlmostEqual(r1["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r2["idq_ma"], 1.50865, places=3)
        self.assertLess(r2["idq_ma"], r1["idq_ma"])
        self.assertAlmostEqual(r2["vgsq_v"], -r2["idq_ma"] * 1.5, places=6)

    def test_ee07_vg_change_moves_qpoint(self):
        r1 = analyze("EE07", CASES["EE07"]["defaults"])
        r2 = analyze("EE07", defaults_with("EE07", vg=3.0))
        self.assertAlmostEqual(r1["idq_ma"], 4.0, places=6)
        self.assertAlmostEqual(r2["idq_ma"], 1.0, places=6)
        self.assertAlmostEqual(r2["vdsq_v"], 13.0, places=6)

    def test_ee07_vt_change_moves_qpoint(self):
        r1 = analyze("EE07", CASES["EE07"]["defaults"])
        r2 = analyze("EE07", defaults_with("EE07", vt=3.0))
        self.assertAlmostEqual(r1["idq_ma"], 4.0, places=6)
        self.assertAlmostEqual(r2["idq_ma"], 1.0, places=6)
        self.assertAlmostEqual(r2["vgsq_v"], 4.0, places=6)

    def test_ee02_vdd_change_keeps_current_changes_vds(self):
        r1 = analyze("EE02", CASES["EE02"]["defaults"])
        r2 = analyze("EE02", defaults_with("EE02", vdd=12.0))
        self.assertAlmostEqual(r1["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r2["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r1["vdsq_v"], 9.0, places=6)
        self.assertAlmostEqual(r2["vdsq_v"], 6.0, places=6)


CASE_DEFAULTS_EE02 = dict(CASES["EE02"]["defaults"])

if __name__ == "__main__":
    unittest.main()
