"""Run the J1-J7 validation cases from docs/validation.md.

Every value printed here comes from the real program under test; nothing is
hard-coded as a result. Exit code 0 means every case passed.
"""

import sys

from src.errors import InputError
from src.jfet_model import transfer_current
from src.self_bias import solve_qpoint

IDSS_MA = 8.0
VP_V = -4.0


def _transfer_case(cid, vgs_v, expected_ma, results):
    observed = transfer_current(IDSS_MA, VP_V, vgs_v)
    results.append(
        {
            "case": cid,
            "input": "IDSS=8 mA, VP=-4 V, VGS={:g} V".format(vgs_v),
            "expected": "ID = {:.3f} mA".format(expected_ma),
            "observed": "ID = {:.3f} mA".format(observed),
            "passed": abs(observed - expected_ma) < 1e-9,
        }
    )


def _qpoint_case(cid, vdd_v, expected_region, must_warn, results):
    r = solve_qpoint(vdd_v, 2.0, 1.0, IDSS_MA, VP_V)
    observed = "IDQ={:.3f} mA, VGSQ={:.3f} V, VDSQ={:.3f} V, {}".format(
        r["idq_ma"], r["vgsq_v"], r["vdsq_v"], r["region"]
    )
    passed = r["region"] == expected_region and r["valid"] == (
        expected_region == "SATURATION"
    )
    if must_warn:
        passed = passed and any("WARNING" in m for m in r["messages"])
    results.append(
        {
            "case": cid,
            "input": "VDD={:g} V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V".format(
                vdd_v
            ),
            "expected": "VDD={:g} V -> {}".format(vdd_v, expected_region),
            "observed": observed,
            "passed": passed,
        }
    )


def _rejection_case(cid, description, attempts, results):
    rejected = []
    for label, call in attempts:
        try:
            call()
        except InputError:
            rejected.append(label)
    results.append(
        {
            "case": cid,
            "input": description,
            "expected": "InputError for all",
            "observed": "rejected: {}".format(", ".join(rejected) or "none"),
            "passed": len(rejected) == len(attempts),
        }
    )


def run_cases():
    results = []

    _transfer_case("J1", 0.0, 8.0, results)
    _transfer_case("J2", -4.0, 0.0, results)
    _transfer_case("J3", -2.0, 2.0, results)
    _qpoint_case("J4", 15.0, "SATURATION", must_warn=False, results=results)
    _qpoint_case("J5", 6.0, "TRIODE", must_warn=True, results=results)
    _rejection_case(
        "J6",
        "VP=+4 V and VGS=+1 V",
        [
            ("VP = +4 V", lambda: transfer_current(8.0, 4.0, 0.0)),
            ("VGS = +1 V", lambda: transfer_current(8.0, -4.0, 1.0)),
        ],
        results,
    )
    _rejection_case(
        "J7",
        "IDSS=inf and VGS=nan",
        [
            ("IDSS = inf", lambda: transfer_current(float("inf"), -4.0, 0.0)),
            ("VGS = nan", lambda: transfer_current(8.0, -4.0, float("nan"))),
        ],
        results,
    )
    return results


def main() -> int:
    results = run_cases()
    header = ("CASE", "INPUT", "EXPECTED", "OBSERVED", "RESULT")
    rows = [
        (r["case"], r["input"], r["expected"], r["observed"],
         "PASS" if r["passed"] else "FAIL")
        for r in results
    ]
    widths = [max(len(str(row[i])) for row in [header] + rows) for i in range(5)]

    def line(values):
        return " | ".join(str(v).ljust(w) for v, w in zip(values, widths))

    print(line(header))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(line(row))

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    print("\n{}/{} cases passed".format(passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
