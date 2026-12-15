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


if __name__ == "__main__":
    unittest.main()
