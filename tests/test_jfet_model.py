import os
import tempfile
import unittest

from src.errors import InputError
from src.jfet_model import transfer_current, validate_jfet_params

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


if __name__ == "__main__":
    unittest.main()
