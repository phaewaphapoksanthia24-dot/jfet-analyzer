"""Run Lab 06 EE01-EE09, sensitivity and model-limit validation cases.

Every value printed comes from the real solver; nothing is hard-coded as a
result. Exit code 0 means every case passed.
"""

import sys

from src.bias_cases import CASES, analyze
from src.errors import InputError

_TOL = 0.01


def _defaults(case_id, **overrides):
    values = dict(CASES[case_id]["defaults"])
    values.update(overrides)
    return values


def _qpoint_case(case_id, expected, results):
    r = analyze(case_id, _defaults(case_id))
    ok = (
        abs(r["idq_ma"] - expected[0]) <= _TOL
        and abs(r["vgsq_v"] - expected[1]) <= _TOL
        and abs(r["vdsq_v"] - expected[2]) <= _TOL
        and r["status"] == "SATURATION"
        and r["model_valid"]
    )
    results.append(
        {
            "case": case_id,
            "input": "defaults: {}".format(CASES[case_id]["title"]),
            "expected": "IDQ={:.3f} mA, VGSQ={:.3f} V, VDSQ={:.3f} V, SATURATION".format(
                expected[0], expected[1], expected[2]
            ),
            "observed": "IDQ={:.3f} mA, VGSQ={:.3f} V, VDSQ={:.3f} V, {}".format(
                r["idq_ma"], r["vgsq_v"], r["vdsq_v"], r["status"]
            ),
            "passed": ok,
        }
    )


def _sensitivity_case(cid, case_id, overrides, check, description, results):
    r = analyze(case_id, _defaults(case_id, **overrides))
    passed, observed = check(r)
    results.append(
        {
            "case": cid,
            "input": description,
            "expected": "changed values satisfy equations and trend",
            "observed": observed,
            "passed": passed,
        }
    )


def _invalid_case(cid, case_id, overrides, results):
    try:
        analyze(case_id, _defaults(case_id, **overrides))
    except InputError as error:
        results.append(
            {
                "case": cid,
                "input": "{} with {}".format(case_id, overrides),
                "expected": "InputError",
                "observed": "rejected: {}".format(error),
                "passed": True,
            }
        )
    else:
        results.append(
            {
                "case": cid,
                "input": "{} with {}".format(case_id, overrides),
                "expected": "InputError",
                "observed": "accepted (BUG)",
                "passed": False,
            }
        )


def run_cases():
    results = []
    expected_defaults = {
        "EE01": (2.0, -2.0, 11.0),
        "EE02": (2.0, -2.0, 9.0),
        "EE03": (4.127, -1.127, 6.746),
        "EE04": (12.5, 1.0, 8.75),
        "EE05": (2.0, -2.0, 9.0),
        "EE06": (11.266, 0.747, 7.114),
        "EE07": (4.0, 4.0, 7.0),
        "EE08": (2.0, 4.0, 10.0),
        "EE09": (4.0, 4.0, 4.0),
    }
    for case_id, expected in expected_defaults.items():
        _qpoint_case(case_id, expected, results)

    def check_rs(r):
        good = (
            abs(r["idq_ma"] - 1.50865) < 0.002
            and abs(r["vgsq_v"] + r["idq_ma"] * 1.5) < 1e-6
            and r["status"] == "SATURATION"
        )
        return good, "IDQ={:.3f} mA, VGSQ={:.3f} V".format(
            r["idq_ma"], r["vgsq_v"]
        )

    _sensitivity_case(
        "S1", "EE02", {"rs": 1.5}, check_rs, "EE02 RS 1 -> 1.5 kΩ", results
    )

    def check_vg(r):
        good = abs(r["idq_ma"] - 1.0) < 1e-6 and abs(r["vdsq_v"] - 13.0) < 1e-6
        return good, "IDQ={:.3f} mA, VDSQ={:.3f} V".format(
            r["idq_ma"], r["vdsq_v"]
        )

    _sensitivity_case(
        "S2", "EE07", {"vg": 3.0}, check_vg, "EE07 VG 4 -> 3 V", results
    )

    def check_vt(r):
        good = abs(r["idq_ma"] - 1.0) < 1e-6 and abs(r["vgsq_v"] - 4.0) < 1e-6
        return good, "IDQ={:.3f} mA, VGSQ={:.3f} V".format(
            r["idq_ma"], r["vgsq_v"]
        )

    _sensitivity_case(
        "S3", "EE07", {"vt": 3.0}, check_vt, "EE07 VT 2 -> 3 V", results
    )

    r_limit = analyze("EE02", _defaults("EE02", vdd=6.0))
    results.append(
        {
            "case": "L1",
            "input": "EE02 VDD 15 -> 6 V",
            "expected": "TRIODE warning, model_valid False",
            "observed": "status={}, model_valid={}, messages={}".format(
                r_limit["status"], r_limit["model_valid"], len(r_limit["messages"])
            ),
            "passed": (
                r_limit["status"] == "TRIODE"
                and not r_limit["model_valid"]
                and any("WARNING" in m for m in r_limit["messages"])
            ),
        }
    )
    r_cutoff = analyze("EE07", _defaults("EE07", vg=1.0))
    results.append(
        {
            "case": "L2",
            "input": "EE07 VG 4 -> 1 V (< VT)",
            "expected": "CUTOFF warning, IDQ=0, model_valid False",
            "observed": "status={}, IDQ={:.3f} mA, model_valid={}".format(
                r_cutoff["status"], r_cutoff["idq_ma"], r_cutoff["model_valid"]
            ),
            "passed": (
                r_cutoff["status"] == "CUTOFF"
                and abs(r_cutoff["idq_ma"]) < 1e-9
                and not r_cutoff["model_valid"]
                and any("WARNING" in m for m in r_cutoff["messages"])
            ),
        }
    )
    _invalid_case("L3", "EE01", {"vg": 1.0}, results)
    return results


def main() -> int:
    results = run_cases()
    header = ("CASE", "INPUT", "EXPECTED", "OBSERVED", "RESULT")
    rows = [
        (
            r["case"],
            r["input"],
            r["expected"],
            r["observed"],
            "PASS" if r["passed"] else "FAIL",
        )
        for r in results
    ]
    widths = [max(len(str(row[i])) for row in [header] + rows) for i in range(5)]

    def line(values):
        safe = [
            str(v).encode("ascii", "replace").decode("ascii") for v in values
        ]
        return " | ".join(v.ljust(w) for v, w in zip(safe, widths))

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
