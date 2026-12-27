"""Chapter 21: cases in which the lenders size the loan on the case that
is run, the tests of both plans, and the yearly table of the plant.

Used by lessons.py; writes expected/tables.txt and the plot data.
Money in k u (thousand units), nominal unless a line says otherwise.
Construction is paid at the end of years -1 and 0. Teaching values.

Run from the project root:   python -m companion.ch21.round2
"""
from __future__ import annotations

import numpy as np

from companion.ch18 import sources as s18
from companion.ch21 import model, sources as src
from companion.ch21.common import DATA, EXPECTED
from plantp import finance as fn

T = src.TERMS
P50 = 295.14
K294 = (P50 - 1.14) / P50                     # own loads of chapter 17
WASH = (234 - 140) / 4270                     # washing not in the budget
OUT: list[str] = []
TT = np.arange(-1, 26)


def say(text: str) -> None:
    OUT.append(text)


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(str(x) for x in row) + "\n")


def crf(r: float, n: int) -> float:
    return r / (1 - (1 + r) ** -n)


# [start: resized]
def resized(**case) -> dict:
    """The model with the loan sized on the same energy, price, costs
    and curtailment as the case itself."""
    return model.run(size_on_case=True, **case)
# [end: resized]


def project_cash(r: dict, dep=None) -> np.ndarray:
    """Cash of the plant without a loan, years -1 to 25: its discounted
    sum at 7.5 % is the NPV the model prints."""
    dep = r["dep"] if dep is None else dep
    base = r["ebitda"] - r["repl"]
    tax = fn.tax_schedule(base, dep, np.zeros(25), T["tax"])
    spend = -r["capex"] * np.array(T["construction"])
    return np.concatenate([spend, base - r["dwc"] - r["decom"] - tax])


def npv_at(cash, rate: float) -> float:
    """Value at the start of operation (end of year 0)."""
    return float((cash / (1 + rate) ** TT).sum())


def payback(r: dict, rate: float = 0.0) -> int:
    cum = np.cumsum(project_cash(r) / (1 + rate) ** TT)
    return int(TT[np.argmax(cum >= 0)])


# [start: late]
def one_year_late(battery: bool = True) -> tuple[float, float]:
    """COD one year late: every receipt moves one year, the owners pay
    interest and half of the running cost meanwhile. Returns that sum
    and the owners' yearly return."""
    r = model.run(battery=battery)
    owners = r["debt"] * T["rate"] + r["opex"][0] / 2
    eq = np.concatenate([r["eq_cash"][:2], [-owners], r["eq_cash"][2:]])
    return owners, fn.irr(eq)
# [end: late]


def balance_sheets(r: dict) -> list[tuple[float, float, float]]:
    """(assets, loan, owners) at the end of each year; assets are built
    without using the loan or the owners' side."""
    fixed = r["capex"] + r["idc"] + r["fee"]
    wc, own, loan, reserve, rows = 0.0, r["uses"] - r["debt"], r["debt"], r["dsra"], []
    for k in range(25):
        fixed -= r["dep"][k]
        wc += r["dwc"][k]
        loan -= r["principal"][k]
        if k == T["tenor"] - 1:
            reserve = 0.0
        profit = (r["revenue"][k] - r["opex"][k] - r["repl"][k] - r["decom"][k]
                  - r["dep"][k] - r["interest"][k] - r["tax"][k])
        own += profit - r["eq_cash"][k + 2]
        rows.append((fixed + wc + reserve, loan, own))
    return rows


def line(r: dict) -> str:
    return (f"loan {r['debt']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}, NPV {r['npv']:,.0f},"
            f" min DSCR {r['min_dscr']:.2f}, uses {r['uses']:,.0f}")


def loans() -> None:
    say("-- loan sized on the case itself")
    cut = dict(opex_scale=1.10, curtail_extra=0.01, energy_scale=0.99)
    r = resized(price_scale=0.97, **cut)
    say("lenders' case, all four cuts true: " + line(r))
    say("  same loan, price stays 70: " + line(model.run(debt=r["debt"], **cut)))
    say("  same loan, sponsor's case: " + line(model.run(debt=r["debt"])))
    for cs in (0.90, 1.00, 1.10):
        row = [fn.breakeven(lambda x: resized(tariff=x, capex_scale=cs, energy_scale=e)["equity_irr"],
                            45.0, 110.0, 0.10) for e in (0.95, 1.00, 1.05)]
        say(f"tariff for 10 %, cost {cs:.2f}, energy 0.95/1.00/1.05: " + " ".join(f"{x:.1f}" for x in row))
    say(f"  the same for S0: {fn.breakeven(lambda x: resized(battery=False, tariff=x)['equity_irr'], 45., 90., .10):.1f}")
    prev = None
    for mw, gwh in {50: 295.63, 60: 315.63, 70: 334.74, 80: 352.81, 90: 369.92}.items():
        extra = (mw - 50) * s18.COST["pv_per_mw_ac"] * (1 + src.CONTINGENCY)
        r = resized(capex_scale=1 + extra / src.capex_total(), energy_scale=gwh / 295.63,
                    opex_scale=1 + (mw - 50) * 10.0 / 4270)
        say(f"PV {mw} MW: extra {extra:,.0f}, energy x {gwh / 295.63:.3f}, " + line(r)
            + ("" if prev is None else f", step {r['npv'] - prev:,.0f}"))
        prev = r["npv"]
    for b, nm in ((True, "S1"), (False, "S0")):
        say(f"{nm} construction +10 %: " + line(resized(battery=b, capex_scale=1.1)))
    say(f"cap: 0.75 x 1.06 x 156,450 = {.75 * 1.06 * src.capex_total():,.0f}; S0 {.75 * 1.06 * src.capex_total(False):,.0f};"
        f" base 1.06 x 156,450 = {1.06 * src.capex_total():,.0f}")
    b = model.run()
    say(f"  a loan at the cap against the base: {(.75 * 1.06 * src.capex_total() / b['debt'] - 1) * 100:+.1f} %")


def energy_steps() -> None:
    say("-- energy 294.0 GWh and the washing cost")
    for b, nm in ((True, "S1"), (False, "S0")):
        o = 4270 if b else 4110
        say(f"{nm} 294.0: " + line(resized(battery=b, energy_scale=K294)))
        say(f"{nm} washing 234 (+94): " + line(resized(battery=b, opex_scale=1 + 94 / o)))
        say(f"{nm} both: " + line(resized(battery=b, energy_scale=K294, opex_scale=1 + 94 / o)))
    for tag, npv in (("295.14", model.run()["npv"]), ("294.0", resized(energy_scale=K294)["npv"])):
        v = npv + 3000
        for p, c in ((.65, 1000), (.60, 1200), (.70, 800)):
            v = p * v - c
        say(f"development tree at {tag}: end value {npv + 3000:,.0f}, start {v:+,.0f}")
    for om in (2904, 3100):
        say(f"wind and PV maintenance {om} instead of 2,300: " + line(resized(opex_scale=1 + (om - 2300) / 4270)))


TESTS = [("base", {}), ("P90 every year", {"energy_scale": src.P90_1Y}),
         ("P99 every year", {"energy_scale": 260.0 / P50}), ("tariff -10 %", {"price_scale": .9}),
         ("opex +10 %", {"opex_scale": 1.1}), ("capex +10 %", {"capex_scale": 1.1}),
         ("loan rate +2 points", {"rate": .08}), ("availability -2 points", {"energy_scale": .95 / .97}),
         ("curtailment +4 %", {"curtail_extra": .04}), ("buyer 6 months late", {"default_months": 6.}),
         ("currency -10 % before close", {"fx_capex": .7 * (1 / .9 - 1)}),
         ("all, no delay", {"energy_scale": src.P90_1Y, "price_scale": .95, "opex_scale": 1.1, "capex_scale": 1.05})]


def tests() -> None:
    say("-- tests of both plans, loan fixed at signature (min DSCR / lock-up years / equity IRR)")
    base = {b: model.run(battery=b) for b in (True, False)}
    rows = []
    for name, kw in TESTS:
        cells = []
        for b in (True, False):
            r = model.run(battery=b, debt=base[b]["debt"], **kw)
            cells.append(f"{r['min_dscr']:.2f} / {int((r['dscr'] < 1.10).sum()):2d} / {r['equity_irr'] * 100:5.2f}")
            rows.append((name, b, r))
        say(f"  {name:28s} S1 {cells[0]}   S0 {cells[1]}")
    pick = ["base", "P90 every year", "P99 every year", "tariff -10 %", "loan rate +2 points", "buyer 6 months late", "all, no delay"]
    csv("ch21-r-stress.csv", "case,s1,s0", [(len(pick) - k, *[f"{r['min_dscr']:.3f}" for n, b, r in rows if n == nm]) for k, nm in enumerate(pick)])
    for b, nm in ((True, "S1"), (False, "S0")):
        d = base[b]["debt"]
        f = lambda key, target, lo=.6: fn.breakeven(lambda k: model.run(battery=b, debt=d, **{key: k})["min_dscr"], lo, 1.0, target)
        c = fn.breakeven(lambda k: model.run(battery=b, debt=d, capex_scale=k)["equity_irr"], 1.0, 1.9, .06)
        say(f"{nm} break-even energy {f('energy_scale', 1.0) * 100:.1f} %, price {70 * f('price_scale', 1.0):.1f}, lock-up {f('energy_scale', 1.10) * 100:.1f} %,"
            f" default {f('energy_scale', 1.05) * 100:.1f} %, capex where owners earn 6 %: +{(c - 1) * 100:.0f} %")
        own, late = one_year_late(b)
        say(f"{nm} one year late: owners pay {own:,.0f}, equity IRR {late * 100:.2f} %")
        for h in (.8, .9, 1.1, 1.2):
            r = model.run(battery=b, debt=d, capex_scale=h)
            say(f"  {nm} construction x {h}: equity IRR {r['equity_irr'] * 100:.1f}")
    from math import erf, sqrt
    phi = lambda z: .5 * (1 + erf(z / sqrt(2)))
    say(f"chance that year 1 is below 92.5 % of P50, sigma 5.1 %: {phi(-.075 / .051) * 100:.1f} %; below 86.1 %: {phi(-.139 / .051) * 100:.2f} %")
    r = model.run(debt=base[True]["debt"], energy_scale=1 - 1.645 * .051)
    say(f"  P95 first year: DSCR {r['dscr'][0]:.2f}")


def money_levels() -> None:
    say("-- price levels")
    keep = dict(T)
    b = model.run()
    T["inflation"] = .06
    r6 = model.run(debt=b["debt"])
    T.update(keep)
    say(f"inflation 6 %: nominal {b['equity_irr'] * 100:.2f} -> {r6['equity_irr'] * 100:.2f}, real {((1 + b['equity_irr']) / 1.025 - 1) * 100:.1f}"
        f" -> {((1 + r6['equity_irr']) / 1.06 - 1) * 100:.1f}, min DSCR {r6['min_dscr']:.2f}")
    for bat, nm in ((True, "S1"), (False, "S0")):
        r = model.run(battery=bat)
        s = r["capex"] * np.array([.4, .6])
        c1 = s[0] * 1.025 ** 2 * 1.05 + s[1] * 1.025                # year-1 money, end of year 0
        real = (r["opex"] + r["repl"] + r["decom"]) / fn.index(.025, 25)
        e = fn.pv(r["energy"], .05)
        say(f"LCOE {nm}, year-1 money: construction {s[0]:,.0f} and {s[1]:,.0f} -> {c1:,.0f}; {(c1 + fn.pv(real, .05)) / e:.1f}"
            f" = {c1 / e:.1f} + {fn.pv(r['opex'] / fn.index(.025, 25), .05) / e:.1f} + {fn.pv((r['repl'] + r['decom']) / fn.index(.025, 25), .05) / e:.1f};"
            f" cost not moved {(r['capex'] + fn.pv(real, .05)) / e:.1f}")
    e_mean = b["energy"].mean()
    say(f"  by hand with 294.0 GWh, S0, moved cost: ({src.capex_total(False):,.0f} x 1.055 x 0.0710 + 4,110) / 284.9;"
        f" factor {(.4 * 1.025 ** 2 * 1.05 + .6 * 1.025):.4f}")
    s = (src.capex_total() + 25 * 4270 + 7000)
    say(f"  no dates at all: ({src.capex_total():,.0f} + 25 x 4,270 + 7,000) / (25 x {e_mean:.1f}) = {s / 25 / e_mean:.1f}")
    # market price 50 constant in real terms for 25 years
    keep = dict(T)
    T.update(tariff_index=.025, ppa_years=25)
    m = model.run(tariff=50.0, sizing_price=.8, extra_revenue=src.SHIFT_VALUE)
    T.update(keep)
    say(f"market 50 in constant money for 25 years, sized at 80 %: loan {m['debt']:,.0f}, equity IRR {m['equity_irr'] * 100:.2f}")
    # quick method for other lives
    for n in (10, 15, 20, 25):
        dep = np.zeros(n)
        dep[:min(n, 20)] = 50.0
        dep[-1] += 1000 - dep.sum()
        infl = fn.index(.025, n)
        need = (1000 - .25 * fn.pv(dep, .075)) / (.75 * fn.pv(infl, .075))
        say(f"life {n} yr: yearly saving that pays back 1,000: quick {1000 * crf(.07, n):.1f}, model {need:.1f}, ratio {1000 * crf(.07, n) / need:.3f}")
    say(f"battery, 15-year cost of ch 19 in year-1 money: {13032 / fn.pv(fn.index(.025, 15), .07) + 261:,.0f}; share"
        f" {375 / (13032 / fn.pv(fn.index(.025, 15), .07) + 261) * 100:.0f} to {455 / (13032 / fn.pv(fn.index(.025, 15), .07) + 261) * 100:.0f} %")
    s0 = model.run(battery=False)
    n1 = fn.breakeven(lambda x: resized(extra_revenue=x)["equity_irr"] - s0["equity_irr"], 0, 4000, 0, 1e-7)
    n2 = fn.breakeven(lambda x: model.run(extra_revenue=x)["npv"] - s0["npv"], 0, 4000, 0, 1e-1)
    g = fn.pv(fn.index(.025, 25), .075)
    say(f"battery revenue for the same NPV {n2:,.0f} (by hand 14,451 / (0.75 x {g:.2f}) = {(s0['npv'] - b['npv']) / .75 / g:,.0f});"
        f" for the owners' 12.76 %: {n1:,.0f}")


def value() -> None:
    say("-- value")
    for bat, nm in ((True, "S1"), (False, "S0")):
        r = model.run(battery=bat)
        c = project_cash(r)
        plain = project_cash(r, fn.straight_line(r["capex"], 20, 25))
        say(f"{nm}: NPV {npv_at(c, .075):,.0f} (model {r['npv']:,.0f}); depreciating construction only {npv_at(plain, .075):,.0f},"
            f" IRR {fn.irr(plain) * 100:.2f}; at the end of year -1 {npv_at(c, .075) / 1.075:,.0f}; owners' cash at 10 % {npv_at(r['eq_cash'], .10):,.0f}")
        say(f"  payback year {payback(r)}, discounted {payback(r, .075)}; NPV at 6 % {npv_at(c, .06):,.0f}, 7 % {npv_at(c, .07):,.0f}, 8 % {npv_at(c, .08):,.0f}, 8.5 % {npv_at(c, .085):,.0f}")
    csv("ch21-r-npv.csv", "r,npv,s0", [(f"{x * 100:.2f}", f"{npv_at(project_cash(model.run()), x) / 1000:.2f}",
        f"{npv_at(project_cash(model.run(battery=False)), x) / 1000:.2f}") for x in np.arange(.04, .1201, .005)])
    b = model.run()
    c = project_cash(b)
    t = np.arange(1, 26)
    d = 1.075 ** -t
    tax_u = fn.tax_schedule(b["ebitda"] - b["repl"], b["dep"], np.zeros(25), .25)
    steps = [("25 x 16.2", 25 * b["ebitda"][0]), ("with growth of prices and costs", b["ebitda"].sum()),
             ("present value of it", (b["ebitda"] * d).sum()), ("tax without a loan", -(tax_u * d).sum()),
             ("replacements, dismantling, working capital", -((b["repl"] + b["decom"] + b["dwc"]) * d).sum()),
             ("construction moved to year 0", npv_at(np.concatenate([c[:2], np.zeros(25)]), .075)), ("NPV", npv_at(c, .075))]
    for nm, x in steps:
        say(f"  bridge {nm:44s} {x / 1000:8.1f}")
    s0 = model.run(battery=False)
    c0 = project_cash(s0)
    tax0 = fn.tax_schedule(s0["ebitda"] - s0["repl"], s0["dep"], np.zeros(25), .25)
    say("  S0 bridge: " + ", ".join(f"{x / 1000:.1f}" for x in (25 * s0["ebitda"][0], s0["ebitda"].sum(), (s0["ebitda"] * d).sum(), -(tax0 * d).sum(),
        -((s0["repl"] + s0["decom"] + s0["dwc"]) * d).sum(), npv_at(np.concatenate([c0[:2], np.zeros(25)]), .075), npv_at(c0, .075))))
    # sinking fund, maintenance reserve, refinancing with the old cap
    for n in (5, 8, 10):
        say(f"fund {n} deposits at 3 %: {b['decom'][-1] * .03 / (1.03 ** n - 1):.0f}")
    r = b["cfads"].copy()
    say(f"maintenance reserve 1,500 x 1.025^11 = {b['repl'][11]:,.0f} over years 9 to 12: {b['repl'][11] / 4:.0f} a year;"
        f" cash of year 12 {r[11]:,.0f} -> {r[11] + .75 * b['repl'][11]:,.0f}")
    say(f"refinancing inside the old cap: {124378 - b['balance'][2] - .01 * 124378:,.0f} released")


def table() -> None:
    for bat, nm in ((True, "S1"), (False, "S0")):
        r = model.run(battery=bat)
        say(f"-- yearly table {nm}, k u of each year: year, energy sold GWh, price, revenue, running cost, replacement+dismantling, tax, wc, cash, instalment, owners")
        for k in range(25):
            out = r["repl"][k] + r["decom"][k]
            say(f"{k + 1:2d} {r['energy'][k]:6.1f} {r['price'][k]:6.1f} {r['revenue'][k]:7,.0f} {r['opex'][k]:6,.0f} {out:6,.0f} {r['tax'][k]:6,.0f}"
                f" {r['dwc'][k]:6,.0f} {r['cfads'][k]:7,.0f} {r['ds'][k]:7,.0f} {r['eq_cash'][k + 2]:7,.0f}")
        say(f"owners pay {-r['eq_cash'][0]:,.0f} and {-r['eq_cash'][1]:,.0f}; receive in all {r['eq_cash'][2:].sum():,.0f}; IRR {fn.irr(r['eq_cash']) * 100:.2f} %")
        f = np.concatenate([[0], r["eq_cash"] / 1000])
        csv(f"ch21-r-owner-{nm.lower()}.csv", "y,cash", [(int(y), f"{x:.2f}") for y, x in zip(TT, r["eq_cash"] / 1000)])
        cash = (r["ebitda"] - r["repl"])[:15]
        o9 = model.operating_lines(dict(model.DEFAULT, battery=bat, energy_scale=src.P90_1Y))
        c9 = (o9["revenue"] - o9["opex"] - o9["repl"])[:15]
        say("cash before tax, years 1-15, P50: " + "; ".join(f"{x:,.0f}" for x in cash) + f" -> PV {fn.pv(cash, .06):,.0f}, x .93 / 1.30 = {fn.pv(cash, .06) * .93 / 1.3:,.0f}")
        say("cash before tax, years 1-15, P90: " + "; ".join(f"{x:,.0f}" for x in c9) + f" -> PV {fn.pv(c9, .06):,.0f}, x .93 / 1.20 = {fn.pv(c9, .06) * .93 / 1.2:,.0f}")
    bs = balance_sheets(model.run())
    say("balance sheets, years 1-3: " + "; ".join(" ".join(f"{x:,.0f}" for x in row) for row in bs[:3]) + f"; largest gap in 25 years {max(abs(a - l - o) for a, l, o in bs):.6f}")


# [start: draws]
def draws(n: int = 4000, battery: bool = True, seed: int = 2160):
    """Owners' return: once with uncertain energy only, once also with a
    15 % chance of a year's delay and a one-sided construction overrun."""
    rng = np.random.default_rng(seed)
    base = model.run(battery=battery)
    owners = base["debt"] * T["rate"] + base["opex"][0] / 2
    one, both = [], []
    for _ in range(n):
        path = (1 + .036 * rng.standard_normal()) * (1 + .036 * rng.standard_normal(25))
        over = 1 + max(0.0, .05 * rng.standard_normal())
        late = rng.random() < .15
        kw = dict(battery=battery, debt=base["debt"], energy_path=path)
        one.append(model.run(**kw)["equity_irr"])
        eq = model.run(capex_scale=over, **kw)["eq_cash"]
        if late:
            eq = np.concatenate([eq[:2], [-owners], eq[2:]])
        both.append(fn.irr(eq))
    return np.array(one) * 100, np.array(both) * 100
# [end: draws]


def spread() -> None:
    say("-- 4,000 draws")
    for bat, nm in ((True, "S1"), (False, "S0")):
        one, both = draws(battery=bat)
        for tag, x in (("energy only", one), ("with delay and overrun", both)):
            say(f"{nm} {tag:24s} P10 {np.percentile(x, 10):.2f}, P50 {np.percentile(x, 50):.2f}, P90 {np.percentile(x, 90):.2f};"
                f" below 10 %: {np.mean(x < 10) * 100:.0f} %; below 6 %: {np.mean(x < 6) * 100:.1f} %")
        if bat:
            bins = np.arange(5.0, 15.01, .5)
            h1, e = np.histogram(one, bins=bins)
            h2, _ = np.histogram(both, bins=bins)
            csv("ch21-r-mc.csv", "x,energy,all", [(f"{a + .25:.2f}", f"{p / 40:.2f}", f"{q / 40:.2f}") for a, p, q in zip(e[:-1], h1, h2)])


def main() -> None:
    for f in (loans, energy_steps, tests, money_levels, value, table, spread):
        f()
    (EXPECTED / "tables.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
