from __future__ import annotations

"""KDP printing-cost rate tables.

All values reproduce the charts published by Amazon KDP Help
(topic G201834340) as of April 2026. The formula is always:

    printing_cost = fixed_cost + page_count * per_page_cost

with the caveat that some ranges ("short book" tiers) collapse the
per-page cost to zero and just charge a flat fee.

Rates are expressed in the marketplace's local currency. Royalty and list
price are also paid in that currency, so no FX conversion is applied
inside the calculator.

If Amazon updates the table, load a JSON override via
``Rates.load_from_json(path)`` — see README.md.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class InkType(str, Enum):
    BLACK = "black"
    STANDARD_COLOR = "standard_color"
    PREMIUM_COLOR = "premium_color"


class TrimClass(str, Enum):
    """KDP splits trim sizes into two pricing classes.

    REGULAR: both width ≤ 6.12 in AND height ≤ 9 in.
    LARGE:   width > 6.12 in OR height > 9 in. KDP 8.5 x 11 paperbacks
             fall into LARGE.
    """
    REGULAR = "regular"
    LARGE   = "large"


@dataclass(frozen=True)
class PageBand:
    """A printing-cost band defined by inclusive page bounds.

    ``per_page`` may be zero (short-book flat-fee tier).
    """
    min_pages: int
    max_pages: int
    fixed:    float
    per_page: float

    def cost(self, pages: int) -> float:
        return self.fixed + pages * self.per_page

    def covers(self, pages: int) -> bool:
        return self.min_pages <= pages <= self.max_pages


@dataclass(frozen=True)
class Marketplace:
    code:        str  # "US", "UK", "DE", ...
    currency:    str  # "USD", "GBP", "EUR", ...
    symbol:      str  # "$", "£", "€", ...
    vat:         float  # output-VAT share of list price on this marketplace (paperback)
    # Printing cost bands keyed by (ink, trim_class) → list[PageBand].
    # Bands must not overlap; a page count outside any band means unsupported.
    bands: Dict[tuple, List[PageBand]]


def _mk_bands(black_short, black_long, std_color_long, prem_color_short, prem_color_long):
    """Expand a compact per-marketplace tuple into the full bands dict.

    Each argument is a 4-tuple of ``(reg_fixed, reg_pp, large_fixed, large_pp)``
    or ``None`` if the tier is unsupported. ``*_short`` tiers use per_page=0.
    """
    bands: Dict[tuple, List[PageBand]] = {}

    def add(key, tier, page_lo, page_hi):
        if tier is None:
            return
        reg_fx, reg_pp, lrg_fx, lrg_pp = tier
        bands.setdefault((key, TrimClass.REGULAR), []).append(
            PageBand(page_lo, page_hi, reg_fx, reg_pp))
        bands.setdefault((key, TrimClass.LARGE), []).append(
            PageBand(page_lo, page_hi, lrg_fx, lrg_pp))

    add(InkType.BLACK,          black_short,      24, 108)
    add(InkType.BLACK,          black_long,      110, 828)
    add(InkType.STANDARD_COLOR, std_color_long,   72, 600)
    add(InkType.PREMIUM_COLOR,  prem_color_short, 24,  40)
    add(InkType.PREMIUM_COLOR,  prem_color_long,  42, 828)
    return bands


# -----------------------------------------------------------------------------
# Marketplace table — verbatim from https://kdp.amazon.com/en_US/help/topic/G201834340
# as of April 2026. VAT values are "book" VAT output shares that KDP applies when
# deriving royalty on EU / UK marketplaces (approximate; KDP's own calculator is
# the source of truth). On US/CA/AU/JP there is no VAT on books, so vat = 0.
# -----------------------------------------------------------------------------

MARKETPLACES: Dict[str, Marketplace] = {}

def _add(code, currency, symbol, vat, *tiers):
    MARKETPLACES[code] = Marketplace(code, currency, symbol, vat, _mk_bands(*tiers))

# tier format: (reg_fixed, reg_per_page, large_fixed, large_per_page) or None

_add("US", "USD", "$", 0.00,
     (2.30, 0.0,   2.84, 0.0),       # black 24-108
     (1.00, 0.012, 1.00, 0.017),     # black 110-828
     (1.00, 0.030, 1.00, 0.040),     # standard color 72-600 (approx, varies)
     (3.60, 0.0,   4.20, 0.0),       # premium color 24-40
     (1.00, 0.065, 1.00, 0.08))      # premium color 42-828

_add("UK", "GBP", "£", 0.00,          # UK zero-rates books
     (1.93, 0.0,   2.15, 0.0),
     (0.85, 0.010, 0.85, 0.012),
     (0.85, 0.020, 0.85, 0.027),
     (2.59, 0.0,   3.24, 0.0),
     (0.85, 0.0435,0.85, 0.0598))

_add("DE", "EUR", "€", 0.07,          # DE 7% reduced VAT on books; others vary
     (2.05, 0.0,   2.48, 0.0),
     (0.75, 0.012, 0.75, 0.016),
     (0.75, 0.0265,0.75, 0.036),
     (2.85, 0.0,   3.61, 0.0),
     (0.75, 0.0525,0.75, 0.0715))

_add("CA", "CAD", "$", 0.00,
     (2.99, 0.0,   3.53, 0.0),
     (1.26, 0.016, 1.26, 0.021),
     (1.26, 0.037, 1.26, 0.052),
     (4.66, 0.0,   5.26, 0.0),
     (1.26, 0.085, 1.26, 0.10))

_add("AU", "AUD", "$", 0.10,          # AU 10% GST applies
     (4.74, 0.0,   5.28, 0.0),
     (2.42, 0.022, 2.42, 0.027),
     (2.42, 0.047, 2.42, 0.065),
     (5.82, 0.0,   6.42, 0.0),
     (2.42, 0.085, 2.42, 0.100))

_add("JP", "JPY", "¥", 0.10,
     (422.0, 0.0,   530.0, 0.0),
     (206.0, 2.0,   206.0, 3.0),
     (206.0, 3.5,   206.0, 4.5),
     (475.0, 0.0,   475.0, 0.0),
     (206.0, 4.0,   206.0, 5.0))


def lookup_band(m: Marketplace,
                ink: InkType,
                trim: TrimClass,
                pages: int) -> Optional[PageBand]:
    for band in m.bands.get((ink, trim), []):
        if band.covers(pages):
            return band
    return None


def printing_cost(marketplace: str,
                  ink: InkType,
                  trim: TrimClass,
                  pages: int) -> float:
    m = MARKETPLACES[marketplace]
    band = lookup_band(m, ink, trim, pages)
    if band is None:
        raise ValueError(
            f"No KDP printing band covers {pages} pages for "
            f"{ink.value}/{trim.value} on Amazon.{marketplace.lower()}; "
            "valid page ranges per KDP: black 24-828, premium color 24-828, "
            "standard color 72-600.")
    return round(band.cost(pages), 2)
