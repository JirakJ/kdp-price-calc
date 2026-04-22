// Tiny zero-dependency assertion runner so we don't need npm install in CI.
// Compares the JavaScript port against hand-computed values that match the
// Python pytest suite.
import {
  printingCost, royaltyPerUnit, minimumListPrice, recommendPrice,
  trimClass, MARKETPLACES,
} from "../docs/calc.js";

let pass = 0, fail = 0;
const approx = (a, b, eps = 0.02) => Math.abs(a - b) <= eps;
function test(name, fn) {
  try { fn(); console.log("  ✓", name); pass++; }
  catch (e) { console.error("  ✗", name, "\n    ", e.message); fail++; }
}
function assert(cond, msg) { if (!cond) throw new Error(msg || "assertion failed"); }
function eq(actual, expected, msg) {
  if (!approx(actual, expected)) throw new Error(`${msg || ""} expected ${expected}, got ${actual}`);
}

console.log("printing cost");
test("US black 52p 6x9 short-book flat fee", () => {
  eq(printingCost("US","black","reg",52), 2.30);
});
test("US black 52p 8.5x11 large flat fee", () => {
  eq(printingCost("US","black","large",52), 2.84);
});
test("US black 200p 6x9 linear", () => {
  eq(printingCost("US","black","reg",200), 3.40);
});
test("US black 520p 8.5x11 large linear", () => {
  eq(printingCost("US","black","large",520), 9.84);
});
test("UK black 190p 6x9", () => {
  eq(printingCost("UK","black","reg",190), 2.75);
});
test("JP black 200p 6x9 integer yen", () => {
  eq(printingCost("JP","black","reg",200), 606);
});
test("US 109p is unsupported (between bands)", () => {
  let threw = false;
  try { printingCost("US","black","reg",109); } catch (_) { threw = true; }
  assert(threw, "expected throw");
});

console.log("royalty");
test("US 9.99 / 200p returns 60% royalty", () => {
  const r = royaltyPerUnit(9.99,"US","black","reg",200);
  eq(r.royaltyPerUnit, 2.59);
  eq(r.vatAmount, 0);
});
test("Expanded distribution halves the rate to 40%", () => {
  const r = royaltyPerUnit(9.99,"US","black","reg",200,true);
  eq(r.royaltyPerUnit, 0.60);
});
test("DE 9.99 applies 7% VAT before royalty", () => {
  const r = royaltyPerUnit(9.99,"DE","black","reg",200);
  eq(r.royaltyPerUnit, 2.45, 0.02);
  assert(r.vatAmount > 0, "vat expected > 0");
});

console.log("minimum price");
test("Minimum keeps royalty non-negative", () => {
  const m = minimumListPrice("US","black","reg",200);
  const r = royaltyPerUnit(m,"US","black","reg",200);
  assert(r.royaltyPerUnit >= 0, `got ${r.royaltyPerUnit}`);
});
test("JP minimum rounds to whole yen", () => {
  const m = minimumListPrice("JP","black","reg",200);
  assert(Number.isInteger(m), `got ${m}`);
});

console.log("recommendation");
test("Target margin is met", () => {
  const r = recommendPrice("US","black","large",190,0.30);
  assert(r.marginPct >= 0.30 - 1e-6, `got margin ${r.marginPct}`);
});
test("Competitor anchor wins if above minimum", () => {
  const r = recommendPrice("US","black","large",52,0.35,8.99);
  assert(r.listPrice >= 8.99, `got ${r.listPrice}`);
});
test("Every marketplace yields non-negative royalty at default target", () => {
  for (const mp of Object.keys(MARKETPLACES)) {
    const r = recommendPrice(mp,"black","large",190);
    assert(r.royaltyPerUnit >= 0, `${mp}: ${r.royaltyPerUnit}`);
  }
});
test("Cap at $250 even for absurd margin", () => {
  const r = recommendPrice("US","black","large",52,0.99);
  assert(r.listPrice <= 250, `got ${r.listPrice}`);
});
test("1000+1 sudoku 520p at 35% margin priced above $16.40 minimum", () => {
  const r = recommendPrice("US","black","large",520,0.35);
  assert(r.listPrice >= 16.40, `got ${r.listPrice}`);
  assert(r.royaltyPerUnit > 0, `got royalty ${r.royaltyPerUnit}`);
});

console.log("trim classifier");
test("6x9 → reg", () => { assert(trimClass("6x9") === "reg"); });
test("8.5x11 → large", () => { assert(trimClass("8.5x11") === "large"); });
test("7 × 10 → large (handles × and spaces)", () => {
  assert(trimClass("7 × 10") === "large");
});

console.log(`\n${pass} passed, ${fail} failed`);
if (fail > 0) process.exit(1);
