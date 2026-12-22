import unittest

from src.errors import InputError
from src.fet_core import (
    FAMILIES,
    curve_points,
    device_current,
    validate_device_params,
)


class ShockleyDeviceTest(unittest.TestCase):
    def test_jfet_midpoint_matches_hand_calculation(self):
        # 8 * (1 - (-2 / -4))^2 = 8 * 0.25 = 2 mA
        self.assertAlmostEqual(
            device_current("jfet", -2, {"idss": 8.0, "vp": -4.0}),
            2.0,
            places=9,
        )

    def test_jfet_at_zero_vgs_equals_idss(self):
        self.assertAlmostEqual(
            device_current("jfet", 0.0, {"idss": 8.0, "vp": -4.0}),
            8.0,
            places=9,
        )

    def test_jfet_at_and_below_pinch_off_is_cutoff(self):
        self.assertAlmostEqual(
            device_current("jfet", -4.0, {"idss": 8.0, "vp": -4.0}), 0.0, places=9
        )
        self.assertAlmostEqual(
            device_current("jfet", -5.0, {"idss": 8.0, "vp": -4.0}), 0.0, places=9
        )

    def test_jfet_positive_vgs_is_rejected(self):
        with self.assertRaises(InputError):
            device_current("jfet", 1.0, {"idss": 8.0, "vp": -4.0})

    def test_dmosfet_allows_positive_vgs(self):
        # 8 * (1 - 1 / -4)^2 = 8 * 1.5625 = 12.5 mA
        self.assertAlmostEqual(
            device_current("dmosfet", 1.0, {"idss": 8.0, "vp": -4.0}),
            12.5,
            places=9,
        )

    def test_dmosfet_at_pinch_off_is_cutoff(self):
        self.assertAlmostEqual(
            device_current("dmosfet", -4.0, {"idss": 8.0, "vp": -4.0}),
            0.0,
            places=9,
        )

    def test_emosfet_at_threshold_is_cutoff(self):
        self.assertAlmostEqual(
            device_current("emosfet", 2.0, {"vt": 2.0, "k": 1.0}), 0.0, places=9
        )

    def test_emosfet_square_law_with_threshold(self):
        self.assertAlmostEqual(
            device_current("emosfet", 4.0, {"vt": 2.0, "k": 1.0}),
            4.0,
            places=9,
        )
        self.assertAlmostEqual(
            device_current("emosfet", 3.0, {"vt": 2.0, "k": 1.0}),
            1.0,
            places=9,
        )


class ValidationTest(unittest.TestCase):
    def test_families_constant(self):
        self.assertEqual(FAMILIES, {"jfet", "dmosfet", "emosfet"})

    def test_unknown_family_rejected(self):
        with self.assertRaises(InputError):
            validate_device_params("bjt", {"idss": 8.0, "vp": -4.0})

    def test_invalid_shockley_params_rejected(self):
        for idss, vp in [(0.0, -4.0), (-1.0, -4.0), (8.0, 0.0), (8.0, 4.0)]:
            with self.subTest(idss=idss, vp=vp):
                with self.assertRaises(InputError):
                    validate_device_params("jfet", {"idss": idss, "vp": vp})

    def test_invalid_emosfet_params_rejected(self):
        for vt, k in [(0.0, 1.0), (-1.0, 1.0), (2.0, 0.0), (2.0, -0.5)]:
            with self.subTest(vt=vt, k=k):
                with self.assertRaises(InputError):
                    validate_device_params("emosfet", {"vt": vt, "k": k})

    def test_non_finite_inputs_rejected(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                with self.assertRaises(InputError):
                    validate_device_params("jfet", {"idss": bad, "vp": -4.0})
                with self.assertRaises(InputError):
                    validate_device_params("emosfet", {"vt": 2.0, "k": bad})
                with self.assertRaises(InputError):
                    device_current("jfet", bad, {"idss": 8.0, "vp": -4.0})


class CurvePointsTest(unittest.TestCase):
    def test_returns_steps_plus_one_points(self):
        points = curve_points("jfet", {"idss": 8.0, "vp": -4.0}, -4.0, 0.0, steps=8)
        self.assertEqual(len(points), 9)
        self.assertAlmostEqual(points[0][0], -4.0, places=9)
        self.assertAlmostEqual(points[-1][0], 0.0, places=9)

    def test_endpoints_and_monotonic_currents(self):
        points = curve_points("jfet", {"idss": 8.0, "vp": -4.0}, -4.0, 0.0, steps=20)
        self.assertAlmostEqual(points[0][1], 0.0, places=9)
        self.assertAlmostEqual(points[-1][1], 8.0, places=9)
        currents = [current for _, current in points]
        self.assertEqual(currents, sorted(currents))

    def test_emosfet_curve_is_flat_until_threshold(self):
        points = curve_points("emosfet", {"vt": 2.0, "k": 1.0}, 0.0, 4.0, steps=4)
        self.assertEqual(points[0], (0.0, 0.0))
        self.assertAlmostEqual(points[2][1], 0.0, places=9)  # VGS = 2 V = VT
        self.assertAlmostEqual(points[3][1], 1.0, places=9)  # VGS = 3 V
        self.assertAlmostEqual(points[4][1], 4.0, places=9)  # VGS = 4 V

    def test_invalid_curve_range_rejected(self):
        with self.assertRaises(InputError):
            curve_points("jfet", {"idss": 8.0, "vp": -4.0}, 0.0, -4.0)
        with self.assertRaises(InputError):
            curve_points("jfet", {"idss": 8.0, "vp": -4.0}, -4.0, 0.0, steps=1)


if __name__ == "__main__":
    unittest.main()
