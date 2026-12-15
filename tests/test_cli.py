import contextlib
import io
import os
import tempfile
import unittest

from src import cli

TMP_DIR = tempfile.mkdtemp()
TMP_PNG = os.path.join(TMP_DIR, "curve.png")


def run_cli(argv):
    """Run the CLI with stdout/stderr captured so test output stays clean."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_qpoint_success_returns_zero(self):
        code, out, _ = run_cli(
            ["qpoint", "--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("2.000 mA", out)

    def test_qpoint_warning_case_is_not_success(self):
        code, out, _ = run_cli(
            ["qpoint", "--idss", "8", "--vp", "-4", "--vdd", "6", "--rd", "2", "--rs", "1"]
        )
        self.assertEqual(code, 3)
        self.assertIn("WARNING", out)

    def test_invalid_vp_returns_two(self):
        code, _, err = run_cli(["transfer", "--idss", "8", "--vp", "4"])
        self.assertEqual(code, 2)
        self.assertIn("ERROR", err)

    def test_transfer_writes_plot(self):
        code, out, _ = run_cli(
            [
                "transfer",
                "--idss", "8",
                "--vp", "-4",
                "--steps", "10",
                "--out", str(TMP_PNG),
            ]
        )
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(TMP_PNG))
        self.assertIn("VGS (V)", out)

    def test_vgs_query_reports_current(self):
        code, out, _ = run_cli(
            ["transfer", "--idss", "8", "--vp", "-4", "--vgs", "-2",
             "--out", os.path.join(TMP_DIR, "q1.png")]
        )
        self.assertEqual(code, 0)
        self.assertIn("2.000 mA", out)
        self.assertIn("VALID", out)

    def test_vgs_at_pinch_off_reports_cutoff(self):
        code, out, _ = run_cli(
            ["transfer", "--idss", "8", "--vp", "-4", "--vgs", "-4",
             "--out", os.path.join(TMP_DIR, "q2.png")]
        )
        self.assertEqual(code, 0)
        self.assertIn("0.000 mA", out)
        self.assertIn("CUTOFF", out)

    def test_positive_vgs_is_rejected_from_cli(self):
        code, _, err = run_cli(
            ["transfer", "--idss", "8", "--vp", "-4", "--vgs", "1",
             "--out", os.path.join(TMP_DIR, "q3.png")]
        )
        self.assertEqual(code, 2)
        self.assertIn("ERROR", err)

    def test_tiny_qpoint_is_not_displayed_as_zero(self):
        code, out, _ = run_cli(
            ["qpoint", "--idss", "8", "--vp", "-0.0001",
             "--vdd", "15", "--rd", "2", "--rs", "1"]
        )
        self.assertEqual(code, 0)
        self.assertNotIn("IDQ    : 0.000 mA", out)

    def test_qpoint_plot_flag_writes_png(self):
        out_png = os.path.join(TMP_DIR, "qpoint_curve.png")
        code, out, _ = run_cli(
            ["qpoint", "--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2",
             "--rs", "1", "--plot", out_png]
        )
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(out_png))
        self.assertIn(out_png, out)


if __name__ == "__main__":
    unittest.main()
