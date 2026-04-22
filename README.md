# kdp-price-calc

Amazon KDP paperback printing-cost and royalty calculator — a small, dependency-free
Python library plus CLI that mirrors the math behind [KDP's Printing Cost & Royalty
Calculator](https://kdp.amazon.com/royalty-calculator) and recommends an
optimal list price per marketplace.

**🌐 Live browser calculator:** <https://jirakj.github.io/kdp-price-calc/>

Built as a sibling tool to
[`sudoku-book-generator`](../sudoku-book-generator) so interior PDFs and
their list prices can be reasoned about together in one pipeline.

## Features

* **Printing cost tables** for every KDP marketplace (US, UK, DE, CA, AU, JP),
  both black-ink and color-ink paperback, both regular and large trim sizes.
  Data reproduces the official KDP help tables; verified against KDP's own
  calculator.
* **Royalty math** for Standard (60 %) and Expanded Distribution (40 %),
  including VAT handling on EU / UK / AU marketplaces.
* **Minimum list price** solver — the zero-royalty floor below which KDP won't
  let you publish.
* **Optimal price recommendation** — meet a target margin, or anchor to a
  known competitor, whichever is higher; rounded up to the marketplace's
  price increment and capped at the KDP $250 ceiling.
* **No runtime dependencies.** Pure stdlib. `pytest` is the only dev dep.
* **Runs in your browser** too — `docs/` is a vanilla-JS port of the same math,
  deployed to GitHub Pages via `actions/deploy-pages`.

## Install

```bash
pip install -e .[dev]
```

## CLI

```bash
# Recommend a list price across every marketplace for a 190-page 8.5x11 B&W book
kdp-price-calc recommend --pages 190 --trim 8.5x11 --ink black --all

# Minimum allowed price for a 520-page 1000+1 sudoku book on Amazon.com
kdp-price-calc min-price --pages 520 --trim 8.5x11 --ink black

# What royalty do I get at list = $9.99?
kdp-price-calc royalty  --price 9.99 --pages 190 --trim 8.5x11 --ink black --all

# Anchor the recommended price to a competitor
kdp-price-calc recommend --pages 190 --trim 8.5x11 --ink black \
               --competitor 12.99 --marketplace US
```

## Library

```python
from kdp_price_calc import recommend_price, InkType, TrimClass

rec = recommend_price(
    marketplace="US",
    ink=InkType.BLACK,
    trim=TrimClass.LARGE,
    pages=520,
    target_margin=0.35,
)
print(rec.list_price, rec.royalty_per_unit, rec.margin_pct)
```

## Caveats

Amazon updates the KDP printing-cost table periodically. The tables in
`src/kdp_price_calc/rates.py` are dated **April 2026**; re-check against
[KDP's help page](https://kdp.amazon.com/en_US/help/topic/G201834340) before
using for a real publication. Open a PR with updated figures.

VAT handling on EU marketplaces uses the prevailing book-output VAT rate (DE
= 7 %). KDP's own calculator may apply slightly different per-country VAT
rates; treat margin recommendations as guidance rather than to-the-cent
forecasts.

## License

MIT
