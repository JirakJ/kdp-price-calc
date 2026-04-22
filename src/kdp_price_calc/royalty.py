from __future__ import annotations

"""Royalty, minimum list price, and optimal-price calculations for KDP paperback.

KDP's paperback royalty formula
===============================

    royalty = (list_price * royalty_rate) - printing_cost

with VAT (where applicable) subtracted from list_price before applying the rate
for EU/UK/AU marketplaces. Available royalty rates for paperback are:

    - Standard (60%) — sold only through Amazon.
    - Expanded Distribution (40%) — sold through Amazon + 3rd-party retailers.
      On "Amazon" channel the rate is still 60% even when ED is on.

The minimum list price is the smallest list that keeps royalty >= 0, rounded
up to the nearest marketplace increment (0.01 for $/£/€, 1 for ¥).

The *maximum* list price is $250 (US) for paperback, with equivalents on
other marketplaces; we cap optimization there.
"""

from dataclasses import dataclass
from typing import Optional

from .rates import (
    InkType,
    TrimClass,
    MARKETPLACES,
    printing_cost,
    Marketplace,
)

STANDARD_RATE  = 0.60
EXPANDED_RATE  = 0.40

# Amazon paperback list-price caps per marketplace (April 2026).
MAX_LIST_PRICE = {
    "US": 250.00, "UK": 250.00, "DE": 250.00, "CA": 250.00,
    "AU": 250.00, "JP": 30000.0,
}

# Smallest price increment accepted by KDP per marketplace.
PRICE_STEP = {
    "US": 0.01, "UK": 0.01, "DE": 0.01, "CA": 0.01,
    "AU": 0.01, "JP": 1.0,
}


def _round_up(value: float, step: float) -> float:
    from math import ceil
    return round(ceil(value / step) * step, 2 if step < 1 else 0)


@dataclass
class PriceBreakdown:
    marketplace:      str
    currency:         str
    list_price:       float
    printing_cost:    float
    vat_amount:       float
    royalty_rate:     float
    royalty_per_unit: float
    margin_pct:       float          # royalty / list_price

    def as_row(self) -> str:
        sym = MARKETPLACES[self.marketplace].symbol
        return (
            f"{self.marketplace:<3}  list={sym}{self.list_price:>7.2f}  "
            f"print={sym}{self.printing_cost:>6.2f}  vat={sym}{self.vat_amount:>5.2f}  "
            f"royalty={sym}{self.royalty_per_unit:>6.2f}  "
            f"margin={self.margin_pct*100:>5.1f}%"
        )


def royalty_per_unit(list_price: float,
                     marketplace: str,
                     ink: InkType,
                     trim: TrimClass,
                     pages: int,
                     expanded: bool = False) -> PriceBreakdown:
    m: Marketplace = MARKETPLACES[marketplace]
    rate = EXPANDED_RATE if expanded else STANDARD_RATE

    pc  = printing_cost(marketplace, ink, trim, pages)
    # KDP derives royalty from the VAT-exclusive price on VAT marketplaces.
    vat_amount = round(list_price - list_price / (1.0 + m.vat), 2) if m.vat else 0.0
    taxable    = list_price - vat_amount

    royalty = round(taxable * rate - pc, 2)
    margin  = (royalty / list_price) if list_price > 0 else 0.0
    return PriceBreakdown(
        marketplace=marketplace, currency=m.currency, list_price=list_price,
        printing_cost=pc, vat_amount=vat_amount, royalty_rate=rate,
        royalty_per_unit=royalty, margin_pct=margin,
    )


def minimum_list_price(marketplace: str,
                       ink: InkType,
                       trim: TrimClass,
                       pages: int,
                       expanded: bool = False) -> float:
    """Smallest list price at which royalty stays non-negative, rounded up
    to the marketplace's minimum price increment."""
    m    = MARKETPLACES[marketplace]
    rate = EXPANDED_RATE if expanded else STANDARD_RATE
    pc   = printing_cost(marketplace, ink, trim, pages)
    # solve (list / (1+vat)) * rate - pc >= 0
    raw  = (pc / rate) * (1.0 + m.vat)
    return _round_up(raw, PRICE_STEP[marketplace])


def recommend_price(marketplace: str,
                    ink: InkType,
                    trim: TrimClass,
                    pages: int,
                    target_margin: float = 0.35,
                    competitor_price: Optional[float] = None,
                    expanded: bool = False) -> PriceBreakdown:
    """Suggest a list price.

    Strategy (in order of priority):

    1. Ensure price >= minimum_list_price.
    2. If ``competitor_price`` is given, anchor to max(competitor, minimum).
    3. Otherwise use the smallest price whose margin meets ``target_margin``.
    4. Always round up to the KDP price increment and never exceed the cap.
    """
    m      = MARKETPLACES[marketplace]
    min_lp = minimum_list_price(marketplace, ink, trim, pages, expanded)
    cap    = MAX_LIST_PRICE[marketplace]

    if competitor_price is not None:
        candidate = max(min_lp, competitor_price)
    else:
        rate = EXPANDED_RATE if expanded else STANDARD_RATE
        pc   = printing_cost(marketplace, ink, trim, pages)
        # solve margin = royalty/list >= target_margin
        # royalty = (list/(1+vat))*rate - pc
        # margin  = (rate/(1+vat)) - pc/list
        # list >= pc / (rate/(1+vat) - target_margin)
        denom = rate / (1.0 + m.vat) - target_margin
        if denom <= 0:
            candidate = cap
        else:
            candidate = max(min_lp, pc / denom)

    candidate = min(_round_up(candidate, PRICE_STEP[marketplace]), cap)
    return royalty_per_unit(candidate, marketplace, ink, trim, pages, expanded)
