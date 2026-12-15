import os
import tempfile
import unittest

from src.errors import InputError
from src.jfet_model import (
    plot_transfer,
    transfer_curve,
    transfer_current,
    validate_jfet_params,
)

TMP_DIR = tempfile.mkdtemp()
TMP_PNG = os.path.join(TMP_DIR, "curve.png")


class TransferCurrentTest(unittest.TestCase):
    def test_at_zero_vgs_equals_idss(self):
        self.assertAlmostEqual(transfer_current(8, -4, 0), 8.0, places=9)

    def test_at_pinch_off_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -4), 0.0, places=9)

    def test_midpoint_matches_hand_calculation(self):
        # 8 * (1 - (-2/-4))**2 = 8 * 0.25 = 2 mA
        self.assertAlmostEqual(transfer_current(8, -4, -2), 2.0, places=9)

    def test_beyond_cutoff_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -5), 0.0, places=9)

    def test_positive_vgs_is_rejected(self):
        with self.assertRaises(InputError):
            transfer_current(8, -4, 1)

    def test_positive_vp_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(8, 4)

    def test_non_positive_idss_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(0, -4)


class NonFiniteInputTest(unittest.TestCase):
    def test_nan_idss_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(float("nan"), -4)

    def test_infinite_idss_is_rejected(self):
        with self.assertRaises(InputError):
            validate_jfet_params(float("inf"), -4)

    def test_nan_vgs_is_rejected(self):
        with self.assertRaises(InputError):
            transfer_current(8, -4, float("nan"))


class TransferCurveTest(unittest.TestCase):
    def test_curve_spans_pinch_off_to_zero(self):
        pts = transfer_curve(8, -4, steps=8)
        self.assertEqual(len(pts), 9)
        self.assertAlmostEqual(pts[0][0], -4.0, places=9)
        self.assertAlmostEqual(pts[-1][0], 0.0, places=9)

    def test_curve_endpoints_have_expected_current(self):
        pts = transfer_curve(8, -4, steps=8)
        self.assertAlmostEqual(pts[0][1], 0.0, places=9)
        self.assertAlmostEqual(pts[-1][1], 8.0, places=9)

    def test_curve_is_monotonic_increasing(self):
        currents = [i for _, i in transfer_curve(8, -4, steps=20)]
        self.assertEqual(currents, sorted(currents))

    def test_plot_writes_png(self):
        path = plot_transfer(transfer_curve(8, -4, steps=8), str(TMP_PNG), 8, -4)
        self.assertTrue(os.path.exists(path))
        self.assertGreater(os.path.getsize(path), 1000)


if __name__ == "__main__":
    unittest.main()
