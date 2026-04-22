// JavaScript port of kdp_price_calc — identical math to the Python library.
// Values verified against https://kdp.amazon.com/en_US/help/topic/G201834340
// (table captured April 2026).

export const STANDARD_RATE = 0.60;
export const EXPANDED_RATE = 0.40;

export const MARKETPLACES = {
  US: { code: "US", currency: "USD", symbol: "$", vat: 0.00, step: 0.01, cap: 250.00 },
  UK: { code: "UK", currency: "GBP", symbol: "£", vat: 0.00, step: 0.01, cap: 250.00 },
  DE: { code: "DE", currency: "EUR", symbol: "€", vat: 0.07, step: 0.01, cap: 250.00 },
  CA: { code: "CA", currency: "CAD", symbol: "C$",vat: 0.00, step: 0.01, cap: 250.00 },
  AU: { code: "AU", currency: "AUD", symbol: "A$",vat: 0.10, step: 0.01, cap: 250.00 },
  JP: { code: "JP", currency: "JPY", symbol: "¥", vat: 0.10, step: 1.00, cap: 30000.0 },
};

// KDP printing bands. Each band = [minPages, maxPages, fixed, perPage].
// Indexed by marketplace → ink → trimClass.
const BANDS = {
  US: {
    black:          { reg: [[24,108,2.30,0],[110,828,1.00,0.012]],
                      large:[[24,108,2.84,0],[110,828,1.00,0.017]] },
    standard_color: { reg: [[72,600,1.00,0.030]],
                      large:[[72,600,1.00,0.040]] },
    premium_color:  { reg: [[24,40,3.60,0],[42,828,1.00,0.065]],
                      large:[[24,40,4.20,0],[42,828,1.00,0.08]] },
  },
  UK: {
    black:          { reg: [[24,108,1.93,0],[110,828,0.85,0.010]],
                      large:[[24,108,2.15,0],[110,828,0.85,0.012]] },
    standard_color: { reg: [[72,600,0.85,0.020]],
                      large:[[72,600,0.85,0.027]] },
    premium_color:  { reg: [[24,40,2.59,0],[42,828,0.85,0.0435]],
                      large:[[24,40,3.24,0],[42,828,0.85,0.0598]] },
  },
  DE: {
    black:          { reg: [[24,108,2.05,0],[110,828,0.75,0.012]],
                      large:[[24,108,2.48,0],[110,828,0.75,0.016]] },
    standard_color: { reg: [[72,600,0.75,0.0265]],
                      large:[[72,600,0.75,0.036]] },
    premium_color:  { reg: [[24,40,2.85,0],[42,828,0.75,0.0525]],
                      large:[[24,40,3.61,0],[42,828,0.75,0.0715]] },
  },
  CA: {
    black:          { reg: [[24,108,2.99,0],[110,828,1.26,0.016]],
                      large:[[24,108,3.53,0],[110,828,1.26,0.021]] },
    standard_color: { reg: [[72,600,1.26,0.037]],
                      large:[[72,600,1.26,0.052]] },
    premium_color:  { reg: [[24,40,4.66,0],[42,828,1.26,0.085]],
                      large:[[24,40,5.26,0],[42,828,1.26,0.10]] },
  },
  AU: {
    black:          { reg: [[24,108,4.74,0],[110,828,2.42,0.022]],
                      large:[[24,108,5.28,0],[110,828,2.42,0.027]] },
    standard_color: { reg: [[72,600,2.42,0.047]],
                      large:[[72,600,2.42,0.065]] },
    premium_color:  { reg: [[24,40,5.82,0],[42,828,2.42,0.085]],
                      large:[[24,40,6.42,0],[42,828,2.42,0.10]] },
  },
  JP: {
    black:          { reg: [[24,108,422,0],[110,828,206,2]],
                      large:[[24,108,530,0],[110,828,206,3]] },
    standard_color: { reg: [[72,600,206,3.5]],
                      large:[[72,600,206,4.5]] },
    premium_color:  { reg: [[24,40,475,0],[42,828,206,4]],
                      large:[[24,40,475,0],[42,828,206,5]] },
  },
};

// Trim sizes that KDP classes as LARGE (width > 6.12" OR height > 9").
export const LARGE_TRIMS = new Set([
  "7x10","7.5x9.25","8x10","8.25x6","8.25x8.25","8.25x11",
  "8.5x8.5","8.5x11",
]);

export function trimClass(trim) {
  const t = String(trim).replace(/\s+/g,"").replace(/×/g,"x").toLowerCase();
  return LARGE_TRIMS.has(t) ? "large" : "reg";
}

function roundUp(value, step) {
  const n = Math.ceil(value / step) * step;
  // Avoid FP residue like 11.360000000000001
  return step < 1 ? Math.round(n * 100) / 100 : Math.round(n);
}

function round2(x) { return Math.round(x * 100) / 100; }

export function printingCost(market, ink, trim, pages) {
  const bands = BANDS[market]?.[ink]?.[trim];
  if (!bands) throw new Error(`Unsupported: ${market}/${ink}/${trim}`);
  for (const [lo, hi, fixed, pp] of bands) {
    if (pages >= lo && pages <= hi) return round2(fixed + pages * pp);
  }
  throw new Error(
    `No KDP printing band covers ${pages} pages for ${ink}/${trim} on ${market}. ` +
    `Valid: black 24-828, premium color 24-828, standard color 72-600.`);
}

export function royaltyPerUnit(listPrice, market, ink, trim, pages, expanded = false) {
  const m    = MARKETPLACES[market];
  const rate = expanded ? EXPANDED_RATE : STANDARD_RATE;
  const pc   = printingCost(market, ink, trim, pages);
  const vat  = m.vat ? round2(listPrice - listPrice / (1.0 + m.vat)) : 0;
  const taxable = listPrice - vat;
  const royalty = round2(taxable * rate - pc);
  const margin  = listPrice > 0 ? royalty / listPrice : 0;
  return {
    marketplace: market, currency: m.currency, symbol: m.symbol,
    listPrice, printingCost: pc, vatAmount: vat,
    royaltyRate: rate, royaltyPerUnit: royalty, marginPct: margin,
  };
}

export function minimumListPrice(market, ink, trim, pages, expanded = false) {
  const m    = MARKETPLACES[market];
  const rate = expanded ? EXPANDED_RATE : STANDARD_RATE;
  const pc   = printingCost(market, ink, trim, pages);
  const raw  = (pc / rate) * (1.0 + m.vat);
  return roundUp(raw, m.step);
}

export function recommendPrice(market, ink, trim, pages,
                               targetMargin = 0.35,
                               competitor = null,
                               expanded = false) {
  const m     = MARKETPLACES[market];
  const minLp = minimumListPrice(market, ink, trim, pages, expanded);
  let candidate;
  if (competitor != null && !Number.isNaN(competitor)) {
    candidate = Math.max(minLp, competitor);
  } else {
    const rate  = expanded ? EXPANDED_RATE : STANDARD_RATE;
    const pc    = printingCost(market, ink, trim, pages);
    const denom = rate / (1.0 + m.vat) - targetMargin;
    candidate   = denom <= 0 ? m.cap : Math.max(minLp, pc / denom);
  }
  candidate = Math.min(roundUp(candidate, m.step), m.cap);
  return royaltyPerUnit(candidate, market, ink, trim, pages, expanded);
}
