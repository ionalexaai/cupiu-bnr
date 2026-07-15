"""Command-line interface: ``cursbnr eur``, ``cursbnr convert 100 eur ron``."""

from __future__ import annotations

import argparse
import sys
from decimal import ROUND_HALF_UP, Decimal

from . import client
from .client import BnrError


def _fmt(d: Decimal, places: str = "0.0001") -> str:
    return str(d.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def _cmd_show(args: argparse.Namespace) -> int:
    rs = client.latest()
    if args.currency:
        rate = rs[args.currency]
        print(f"1 {rate.currency} = {_fmt(rate.ron_per_unit)} RON  ({rs.date})")
    else:
        print(f"BNR reference rates — {rs.date}")
        for rate in sorted(rs, key=lambda r: r.currency):
            print(f"  {rate.currency}  {_fmt(rate.ron_per_unit)}")
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    out = client.convert(args.amount, args.src, args.dst)
    print(f"{args.amount} {args.src.upper()} = {_fmt(out, '0.01')} {args.dst.upper()}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="cupiu-bnr",
        description="Official BNR exchange rates. Live rates & history: https://cupiu.ro",
    )
    sub = parser.add_subparsers(dest="cmd")

    p_show = sub.add_parser("show", help="show today's rates (or one currency)")
    p_show.add_argument("currency", nargs="?", help="e.g. EUR, USD")
    p_show.set_defaults(func=_cmd_show)

    p_conv = sub.add_parser("convert", help="convert an amount between currencies")
    p_conv.add_argument("amount")
    p_conv.add_argument("src")
    p_conv.add_argument("dst")
    p_conv.set_defaults(func=_cmd_convert)

    raw = list(sys.argv[1:] if argv is None else argv)
    # Bare `cursbnr` or `cursbnr EUR` -> treat as the `show` command.
    if not raw or (raw[0] not in {"show", "convert", "-h", "--help"}):
        raw = ["show", *raw]

    args = parser.parse_args(raw)

    try:
        return args.func(args)
    except BnrError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
