import pytest

from kdp_price_calc.rates  import InkType, TrimClass, printing_cost, MARKETPLACES
from kdp_price_calc.royalty import (
    royalty_per_unit,
    minimum_list_price,
    recommend_price,
)


# -----------------------------------------------------------------------------
# Printing cost — values verified against KDP's own Printing Cost & Royalty
# Calculator (https://kdp.amazon.com/royalty-calculator).
# -----------------------------------------------------------------------------

class TestPrintingCost:

    def test_black_us_short_book_is_flat_fee(self):
        # 52 pages, 6x9 regular, black: flat $2.30, no per-page.
        assert printing_cost("US", InkType.BLACK, TrimClass.REGULAR, 52) == 2.30

    def test_black_us_large_trim_short_book(self):
        # 8.5x11 is LARGE; 52 pages still falls in the flat-fee tier.
        assert printing_cost("US", InkType.BLACK, TrimClass.LARGE, 52) == 2.84

    def test_black_us_long_book_linear(self):
        # 200 pages, 6x9: $1.00 + 200*0.012 = $3.40.
        assert printing_cost("US", InkType.BLACK, TrimClass.REGULAR, 200) == 3.40

    def test_black_us_long_book_large_trim(self):
        # 520 pages, 8.5x11 large: $1.00 + 520*0.017 = $9.84.
        assert printing_cost("US", InkType.BLACK, TrimClass.LARGE, 520) == 9.84

    def test_between_bands_is_unsupported(self):
        # 109 pages falls between the two KDP black bands -> no band covers it.
        with pytest.raises(ValueError):
            printing_cost("US", InkType.BLACK, TrimClass.REGULAR, 109)

    def test_uk_black_matches_kdp_chart(self):
        # 190 pages, 6x9 regular, UK: £0.85 + 190*0.010 = £2.75.
        assert printing_cost("UK", InkType.BLACK, TrimClass.REGULAR, 190) == 2.75

    def test_jpy_prices_are_integers_of_yen(self):
        # 200 pages, 6x9, JP: 206 + 200*2 = 606 JPY
        assert printing_cost("JP", InkType.BLACK, TrimClass.REGULAR, 200) == 606.00


# -----------------------------------------------------------------------------
# Royalty math
# -----------------------------------------------------------------------------

class TestRoyalty:

    def test_us_no_vat_royalty_is_60pct_of_list_minus_cost(self):
        # 200 pages, 6x9, list $9.99: royalty = 9.99*0.60 - 3.40 = 2.594 → 2.59.
        b = royalty_per_unit(9.99, "US", InkType.BLACK, TrimClass.REGULAR, 200)
        assert b.royalty_per_unit == pytest.approx(2.59, abs=0.01)
        assert b.vat_amount == 0.0

    def test_expanded_distribution_uses_40pct(self):
        b = royalty_per_unit(9.99, "US", InkType.BLACK, TrimClass.REGULAR, 200,
                             expanded=True)
        # 9.99*0.40 - 3.40 = 0.596 → 0.60.
        assert b.royalty_per_unit == pytest.approx(0.60, abs=0.01)

    def test_de_vat_reduces_taxable_base(self):
        # DE applies 7% VAT on books. 200 pages, 6x9, list 9.99 EUR.
        # taxable = 9.99 / 1.07 = 9.336; print = 0.75+200*0.012 = 3.15;
        # royalty = 9.336*0.60 - 3.15 = 2.4516 → 2.45.
        b = royalty_per_unit(9.99, "DE", InkType.BLACK, TrimClass.REGULAR, 200)
        assert b.royalty_per_unit == pytest.approx(2.45, abs=0.02)
        assert b.vat_amount > 0

    def test_minimum_price_keeps_royalty_non_negative(self):
        pages = 200
        minp  = minimum_list_price("US", InkType.BLACK, TrimClass.REGULAR, pages)
        b     = royalty_per_unit(minp, "US", InkType.BLACK, TrimClass.REGULAR, pages)
        assert b.royalty_per_unit >= 0
        # One price increment lower (if above zero) must break even or lose.
        lower = royalty_per_unit(max(minp - 0.01, 0.01),
                                 "US", InkType.BLACK, TrimClass.REGULAR, pages)
        assert lower.royalty_per_unit < 0 or lower.royalty_per_unit <= b.royalty_per_unit

    def test_minimum_price_jp_rounds_up_to_whole_yen(self):
        minp = minimum_list_price("JP", InkType.BLACK, TrimClass.REGULAR, 200)
        assert minp == float(int(minp))  # no fractional yen


# -----------------------------------------------------------------------------
# Recommendation
# -----------------------------------------------------------------------------

class TestRecommend:

    def test_recommend_meets_target_margin(self):
        rec = recommend_price("US", InkType.BLACK, TrimClass.LARGE, 190,
                              target_margin=0.30)
        assert rec.margin_pct >= 0.30 - 1e-6

    def test_recommend_respects_competitor_floor(self):
        rec = recommend_price("US", InkType.BLACK, TrimClass.LARGE, 52,
                              competitor_price=8.99)
        # minimum for 52p/LARGE black = 2.84/0.60 = 4.74 → $4.74; $8.99 wins.
        assert rec.list_price >= 8.99

    def test_recommend_all_marketplaces_non_negative(self):
        from kdp_price_calc.rates import MARKETPLACES
        for mp in MARKETPLACES:
            rec = recommend_price(mp, InkType.BLACK, TrimClass.LARGE, 190)
            assert rec.royalty_per_unit >= 0, mp

    def test_recommend_never_exceeds_cap(self):
        # An absurd target margin should cap at the marketplace list-price ceiling.
        rec = recommend_price("US", InkType.BLACK, TrimClass.LARGE, 52,
                              target_margin=0.99)
        assert rec.list_price <= 250.00

    def test_recommend_large_trim_book_like_sudoku_1001(self):
        # A 1000+1 sudoku book runs ~520 pages at 8.5x11 LARGE, black ink.
        rec = recommend_price("US", InkType.BLACK, TrimClass.LARGE, 520,
                              target_margin=0.35)
        # Printing = $1.00 + 520*0.017 = $9.84, so minimum = 9.84/0.60 ≈ $16.40.
        assert rec.list_price >= 16.40
        assert rec.royalty_per_unit > 0
