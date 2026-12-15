"""Command line interface for the JFET bias checker.

Exit codes:
    0  success
    2  invalid input (InputError)
    3  computed, but the result is outside the model's valid region
"""

import argparse
import sys

from src.errors import InputError
from src.jfet_model import plot_transfer, transfer_curve, transfer_current
from src.self_bias import solve_qpoint

DEFAULT_OUT = "outputs/transfer_curve.png"


def _fmt(value: float) -> str:
    """Three decimals, but never show a non-zero value as 0.000."""
    if value != 0.0 and abs(value) < 0.0005:
        return "{:.6g}".format(value)
    return "{:.3f}".format(value)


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
    transfer.add_argument("--vgs", type=float, default=None,
                          help="also report ID at this VGS in V")
    transfer.add_argument("--out", default=DEFAULT_OUT,
                          help="output PNG path (default: %(default)s)")

    qpoint = sub.add_parser("qpoint", help="solve the self-bias Q point")
    _add_jfet_args(qpoint)
    qpoint.add_argument("--vdd", type=float, required=True, help="supply voltage in V")
    qpoint.add_argument("--rd", type=float, required=True, help="drain resistor in kOhm")
    qpoint.add_argument("--rs", type=float, required=True, help="source resistor in kOhm")
    qpoint.add_argument("--plot", default=None,
                        help="also write the curve with the Q point marked to this PNG")
    return parser


def _run_transfer(args: argparse.Namespace) -> int:
    probe = None
    status = None
    if args.vgs is not None:
        id_at_vgs = transfer_current(args.idss, args.vp, args.vgs)
        status = "CUTOFF" if args.vgs <= args.vp else "VALID"
        probe = {"vgsq_v": args.vgs, "idq_ma": id_at_vgs}

    points = transfer_curve(args.idss, args.vp, steps=args.steps)
    out = plot_transfer(
        points, args.out, args.idss, args.vp,
        qpoint=probe,
        point_label="Operating point",
    )

    print("Transfer characteristic: IDSS = {:g} mA, VP = {:g} V".format(
        args.idss, args.vp))
    if probe is not None:
        if status == "CUTOFF":
            note = "VGS <= VP, device is in cutoff"
        else:
            note = "VP <= VGS <= 0"
        print("  VGS    : {} V".format(_fmt(probe["vgsq_v"])))
        print("  ID     : {} mA".format(_fmt(probe["idq_ma"])))
        print("  Status : {} ({})".format(status, note))
        print("")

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
    print("  IDQ    : {} mA".format(_fmt(result["idq_ma"])))
    print("  VGSQ   : {} V  (= -IDQ * RS)".format(_fmt(result["vgsq_v"])))
    print("  VDSQ   : {} V  (= VDD - IDQ * (RD + RS))".format(
        _fmt(result["vdsq_v"])))
    print("  VGS-VP : {} V  (minimum VDS for saturation)".format(
        _fmt(result["vds_min_sat_v"])))
    print("  Region : {}".format(result["region"]))

    if args.plot:
        points = transfer_curve(args.idss, args.vp)
        out = plot_transfer(
            points, args.plot, args.idss, args.vp,
            qpoint=result,
            point_label="Q point",
        )
        print("  Plot   : {}".format(out))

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
