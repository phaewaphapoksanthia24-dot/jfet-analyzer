import unittest

from src.errors import InputError
from src.jfet_model import transfer_current
from src.self_bias import solve_qpoint


class SolveQPointTest(unittest.TestCase):
    def test_reference_case_is_saturation(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 9.0, places=6)
        self.assertEqual(r["region"], "SATURATION")
        self.assertTrue(r["valid"])
        self.assertEqual(r["messages"], [])

    def test_low_supply_flags_triode_warning(self):
        r = solve_qpoint(6, 2, 1, 8, -4)
        self.assertEqual(r["region"], "TRIODE")
        self.assertFalse(r["valid"])
        self.assertEqual(len(r["messages"]), 1)
        self.assertIn("WARNING", r["messages"][0])

    def test_self_bias_equation_is_satisfied(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        self.assertAlmostEqual(r["vgsq_v"], -r["idq_ma"] * 1, places=9)

    def test_shockley_is_satisfied_at_solution(self):
        r = solve_qpoint(15, 2, 1, 8, -4)
        expected = transfer_current(8, -4, r["vgsq_v"])
        self.assertAlmostEqual(r["idq_ma"], expected, places=6)

    def test_zero_source_resistance_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(15, 2, 0, 8, -4)

    def test_non_positive_supply_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(0, 2, 1, 8, -4)

    def test_negative_rd_is_rejected(self):
        with self.assertRaises(InputError):
            solve_qpoint(15, -1, 1, 8, -4)


if __name__ == "__main__":
    unittest.main()
