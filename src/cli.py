"""Command line interface for the JFET bias checker.

Exit codes:
    0  success
    2  invalid input (InputError)
    3  computed, but the result is outside the model's valid region
"""

import argparse
import sys

from src.errors import InputError
from src.jfet_model import plot_transfer, transfer_curve
from src.self_bias import solve_qpoint

DEFAULT_OUT = "outputs/transfer_curve.png"


def _add_jfet_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--idss", type=float, required=True,
                        help="saturation drain current IDSS in mA")
    parser.add_argument("--vp", type=float, required=True,
                        help="pinch-off voltage VP = VGS(off) in V (negative)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jfet-analyzer",
        description="N-channel JFET transfer characteristic and self-bias Q point.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    transfer = sub.add_parser("transfer", help="plot ID (mA) vs VGS (V)")
    _add_jfet_args(transfer)
    transfer.add_argument("--steps", type=int, default=41,
                          help="number of intervals between VP and 0 V")
    transfer.add_argument("--out", default=DEFAULT_OUT,
                          help="output PNG path (default: %(default)s)")

    qpoint = sub.add_parser("qpoint", help="solve the self-bias Q point")
    _add_jfet_args(qpoint)
    qpoint.add_argument("--vdd", type=float, required=True, help="supply voltage in V")
    qpoint.add_argument("--rd", type=float, required=True, help="drain resistor in kOhm")
    qpoint.add_argument("--rs", type=float, required=True, help="source resistor in kOhm")
    return parser


def _run_transfer(args: argparse.Namespace) -> int:
    points = transfer_curve(args.idss, args.vp, steps=args.steps)
    out = plot_transfer(points, args.out, args.idss, args.vp)

    print("Transfer characteristic: IDSS = {:g} mA, VP = {:g} V".format(args.idss, args.vp))
    print("{:>10} | {:>10}".format("VGS (V)", "ID (mA)"))
    print("-" * 23)
    step = max(1, len(points) // 4)
    for index in sorted(set(list(range(0, len(points), step)) + [len(points) - 1])):
        vgs, id_ma = points[index]
        print("{:>10.3f} | {:>10.3f}".format(vgs, id_ma))
    print("\nPlot written to {}".format(out))
    return 0


def _run_qpoint(args: argparse.Namespace) -> int:
    result = solve_qpoint(args.vdd, args.rd, args.rs, args.idss, args.vp)

    print("Self-bias Q point (N-channel JFET)")
    print("  Inputs : IDSS = {:g} mA, VP = {:g} V, VDD = {:g} V, "
          "RD = {:g} kOhm, RS = {:g} kOhm".format(
              args.idss, args.vp, args.vdd, args.rd, args.rs))
    print("  IDQ    : {:.3f} mA".format(result["idq_ma"]))
    print("  VGSQ   : {:.3f} V  (= -IDQ * RS)".format(result["vgsq_v"]))
    print("  VDSQ   : {:.3f} V  (= VDD - IDQ * (RD + RS))".format(result["vdsq_v"]))
    print("  VGS-VP : {:.3f} V  (minimum VDS for saturation)".format(
        result["vds_min_sat_v"]))
    print("  Region : {}".format(result["region"]))

    if result["valid"]:
        print("  Status : OK - Q point is inside the Shockley saturation region")
        return 0

    for message in result["messages"]:
        print("  {}".format(message))
    print("  Status : WARNING - these values are not a usable Q point")
    return 3


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "transfer":
            return _run_transfer(args)
        return _run_qpoint(args)
    except InputError as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
