import contextlib
import io
import unittest

from src import verify_ee_cases


class VerifyEECasesScriptTest(unittest.TestCase):
    def test_all_validation_cases_pass(self):
        results = verify_ee_cases.run_cases()
        self.assertEqual(len(results), 15)
        self.assertTrue(all(r["passed"] for r in results))

    def test_main_output_can_be_encoded_as_ascii_for_windows_console(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = verify_ee_cases.main()
        self.assertEqual(code, 0)
        # Windows cp874 console cannot encode middle dots or ohm signs.
        out.getvalue().encode("ascii")


if __name__ == "__main__":
    unittest.main()
