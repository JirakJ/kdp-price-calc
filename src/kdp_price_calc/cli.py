from __future__ import annotations

"""Command line entry point.

Usage examples::

    # Single marketplace recommendation
    kdp-price-calc recommend --pages 52 --trim 8.5x11 --ink black

    # All supported marketplaces side by side
    kdp-price-calc recommend --pages 190 --trim 6x9 --ink black --all

    # Print minimum list price only
    kdp-price-calc min-price --pages 520 --trim 8.5x11 --ink black

    # Reverse lookup: given a list price, report the royalty
    kdp-price-calc royalty --price 9.99 --pages 190 --trim 8.5x11 --ink black
"""

import argparse
import sys
from typing import Iterable

from .rates import InkType, TrimClass, MARKETPLACES
from .royalty import (
    royalty_per_unit,
    minimum_list_price,
    recommend_price,
    PriceBreakdown,
)

# Trim sizes classed as LARGE by KDP (width > 6.12" OR height > 9").
_LARGE_TRIMS = {"7x10", "7.5x9.25", "8x10", "8.25x6", "8.25x8.25",
                "8.25x11", "8.5x8.5", "8.5x11"}


def _trim_class(trim: str) -> TrimClass:
    trim = trim.replace(" ", "").lower().replace("×", "x")
    return TrimClass.LARGE if trim in _LARGE_TRIMS else TrimClass.REGULAR


def _ink(ink: str) -> InkType:
    ink = ink.lower()
    return {
        "black": InkType.BLACK,
        "bw":    InkType.BLACK,
        "std":   InkType.STANDARD_COLOR,
        "standard-color": InkType.STANDARD_COLOR,
        "premium-color":  InkType.PREMIUM_COLOR,
        "color": InkType.PREMIUM_COLOR,
    }[ink]


def _markets(args) -> Iterable[str]:
    if args.all:
        return list(MARKETPLACES.keys())
    return [args.marketplace.upper()]


def _format_table(rows: Iterable[PriceBreakdown]) -> str:
    lines = [r.as_row() for r in rows]
    return "\n".join(lines)


def _cmd_recommend(args) -> int:
    trim = _trim_class(args.trim)
    ink  = _ink(args.ink)
    rows = [
        recommend_price(
            mp, ink, trim, args.pages,
            target_margin=args.target_margin,
            competitor_price=args.competitor,
            expanded=args.expanded,
        )
        for mp in _markets(args)
    ]
    print(_format_table(rows))
    return 0


def _cmd_min(args) -> int:
    trim = _trim_class(args.trim)
    ink  = _ink(args.ink)
    for mp in _markets(args):
        m = MARKETPLACES[mp]
        lp = minimum_list_price(mp, ink, trim, args.pages, args.expanded)
        print(f"{mp:<3}  min_list={m.symbol}{lp:.2f} {m.currency}")
    return 0


def _cmd_royalty(args) -> int:
    trim = _trim_class(args.trim)
    ink  = _ink(args.ink)
    rows = [
        royalty_per_unit(args.price, mp, ink, trim, args.pages, args.expanded)
        for mp in _markets(args)
    ]
    print(_format_table(rows))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="kdp-price-calc",
        description=(
            "Amazon KDP paperback printing-cost and royalty calculator. "
            "Recommends optimal list prices per marketplace based on page "
            "count, trim size, ink type, and target margin."
        ),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def _common(sp):
        sp.add_argument("--pages", type=int, required=True,
                        help="Interior page count (must be even; 24-828).")
        sp.add_argument("--trim", default="8.5x11",
                        help="Trim size like 6x9 or 8.5x11 (default: 8.5x11).")
        sp.add_argument("--ink", default="black",
                        help="black | standard-color | premium-color.")
        sp.add_argument("--expanded", action="store_true",
                        help="Use 40%% Expanded Distribution royalty.")
        sp.add_argument("--marketplace", "-m", default="US",
                        help="Marketplace code: US UK DE CA AU JP.")
        sp.add_argument("--all", action="store_true",
                        help="Report every supported marketplace.")

    sp_r = sub.add_parser("recommend",
        help="Recommend an optimal list price.")
    _common(sp_r)
    sp_r.add_argument("--target-margin", type=float, default=0.35,
        help="Target royalty/list ratio (default 0.35 = ~35%% margin).")
    sp_r.add_argument("--competitor", type=float, default=None,
        help="Anchor to this competitor price if it is above the minimum.")
    sp_r.set_defaults(func=_cmd_recommend)

    sp_m = sub.add_parser("min-price",
        help="Report the minimum allowed list price (zero-royalty floor).")
    _common(sp_m)
    sp_m.set_defaults(func=_cmd_min)

    sp_y = sub.add_parser("royalty",
        help="Given a list price, report the per-unit royalty.")
    _common(sp_y)
    sp_y.add_argument("--price", type=float, required=True,
        help="List price in marketplace currency.")
    sp_y.set_defaults(func=_cmd_royalty)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
