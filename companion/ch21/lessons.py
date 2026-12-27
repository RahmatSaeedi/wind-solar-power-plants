"""Chapter 21 (rewrite): every number of the lessons that the older scripts
do not print, plus the plot data of the new figures.

Money in k u (thousand units). Year 1 = first operating year; construction is
paid at the end of years -1 and 0; operating cash is counted at the end of
its year. All prices, rates and terms are teaching values.

Run from the project root:   python -m companion.ch21.lessons
Writes companion/ch21/expected/lessons.txt and diagrams/data/ch21-r-*.csv.
"""
from __future__ import annotations

import numpy as np

from companion.ch21 import model, sources as src
from companion.ch21.common import DATA, EXPECTED
from plantp import finance as fn

T = src.TERMS
P50 = 295.14
OUT: list[str] = []


def say(text: str) -> None:
    OUT.append(text)


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(str(x) for x in row) + "\n")


def crf(r: float, n: int) -> float:
    """Capital recovery factor: yearly payment per unit borrowed."""
    return r / (1 - (1 + r) ** -n)


# ----------------------------------------------------------- small boxes
def small() -> None:
    say("-- small boxes")
    i, p, b = fn.annuity_debt(100.0, 0.10, 3)
    say(f"loan 100, 10 %, 3 yr: payment {i[0] + p[0]:.2f}; interest {np.round(i, 2).tolist()};"
        f" principal {np.round(p, 2).tolist()}; balance {np.round(b, 2).tolist()}")
    say(f"crf: 7 %/25 {crf(.07, 25):.4f}; 6 %/15 {crf(.06, 15):.5f}; 5 %/25 {crf(.05, 25):.4f};"
        f" 7.5 %/25 {crf(.075, 25):.4f}; 10 %/3 {crf(.10, 3):.4f}")
    box = [-100, 30, 30, 30, 30, 30]
    say(f"box -100, 5 x 30: NPV 10 % {30 / crf(.10, 5) - 100:.2f}, NPV 20 % {30 / crf(.20, 5) - 100:.2f},"
        f" IRR {fn.irr(box) * 100:.2f} %")
    say(f"small box -10, +15 after one year: IRR 50 %, NPV 10 % {15 / 1.1 - 10:.2f};"
        f" large -100, +130: IRR 30 %, NPV {130 / 1.1 - 100:.2f}")
    say(f"-100, +230, -132: IRR 10 and 20 %; NPV at 15 % {-100 + 230 / 1.15 - 132 / 1.15 ** 2:.3f}")
    csv("ch21-r-npvbox.csv", "r,npv",
        [(k, f"{30 * sum((1 + k / 100) ** -t for t in range(1, 6)) - 100:.3f}") for k in range(0, 26)])
    # one-year leverage
    for name, ret in (("good", 0.08), ("bad", 0.04)):
        left = 100 * (1 + ret) - 70 * 1.06
        say(f"leverage one year, {name}: plant {ret * 100:.0f} %, owner gets {left:.1f} on 30 = {(left / 30 - 1) * 100:+.1f} %")


# ----------------------------------------------------------- real and nominal
def rates() -> None:
    say("-- rates")
    i = T["inflation"]
    say(f"nominal 7.5 % = real {(1.075 / (1 + i) - 1) * 100:.2f} %; real 7 % = nominal {(1.07 * (1 + i) - 1) * 100:.2f} %;"
        f" real 5 % = nominal {(1.05 * (1 + i) - 1) * 100:.3f} %; 10 % nominal = real {(1.10 / (1 + i) - 1) * 100:.2f} %")
    b = model.run()
    spend = [-0.4 * b["capex"], -0.6 * b["capex"]]
    pre = np.concatenate([spend, b["ebitda"] - b["repl"] - b["dwc"] - b["decom"]])
    k = fn.irr(pre)
    say(f"project IRR before tax {k * 100:.2f} % nominal = {((1 + k) / (1 + i) - 1) * 100:.2f} % real;"
        f" after tax {b['project_irr'] * 100:.2f} % nominal")
    # one small extra purchase judged both ways: 1,000 now, saves 100 a year (year-1 money)
    quick = 100 / crf(.07, 25) - 1000
    save = 100 * fn.index(i, 25)
    dep = np.zeros(25)
    dep[:20] = 50.0
    full = fn.pv(save - 0.25 * (save - dep), T["wacc"]) - 1000
    say(f"purchase 1,000 saving 100/yr: quick 7 % constant money {quick:+.0f}; model way 7.5 % nominal, after tax {full:+.0f};"
        f" pre-tax 7.5 % nominal {fn.pv(save, T['wacc']) - 1000:+.0f}; pv dep shield {0.25 * fn.pv(dep, T['wacc']):.0f}")
    say(f"  wrong: constant money at 7.5 % nominal {100 / crf(.075, 25) - 1000:+.0f};"
        f" break-even saving quick {1000 * crf(.07, 25):.1f}")
    # after-tax project NPV against the rate
    after = pre.copy()
    tax_u = fn.tax_schedule(b["ebitda"] - b["repl"], b["dep"], np.zeros(25), T["tax"])
    after[2:] -= tax_u
    tt = np.arange(-1, 26)
    npv = lambda c, r: float((c / (1 + r) ** tt).sum())
    say("NPV after tax at 6, 7, 7.5, 8, 9 %: " + ", ".join(f"{npv(after, r):,.0f}" for r in (.06, .07, .075, .08, .09))
        + f"; at 0 %: {npv(after, 0.0):,.0f}")
    say(f"undiscounted: margin year 1 {b['ebitda'][0]:,.0f}, x 25 = {25 * b['ebitda'][0]:,.0f}; / capex {25 * b['ebitda'][0] / b['capex']:.2f}")
    say(f"  that margin at 7.5 %, constant: PV {b['ebitda'][0] / crf(.075, 25):,.0f}")
    # value of 1 unit in year t
    say(f"1 unit of year 10, 25 at 7.5 %: {1.075 ** -10:.2f}, {1.075 ** -25:.2f}")
    say(f"annuity factors: 7 %/25 {1 / crf(.07, 25):.2f}; 7.5 %/25 {1 / crf(.075, 25):.2f}; real 4.88 %/25 {1 / crf(1.075 / 1.025 - 1, 25):.2f}")


# ----------------------------------------------------------- LCOE by hand
def lcoe() -> None:
    say("-- LCOE")
    b = model.run()
    e_mean = b["energy"].mean() * 1000
    for r in (.05, .07):
        say(f"hand LCOE at {r * 100:.0f} % constant money: ({b['capex']:,.0f} x {crf(r, 25):.4f} + 4,270) / {e_mean:,.0f}"
            f" = {(b['capex'] * crf(r, 25) + 4270) / e_mean * 1000:.1f}")
    s0 = src.capex_total(False)
    say(f"  S0 at 5 %: {(s0 * crf(.05, 25) + 4110) / e_mean * 1000:.1f}; at 7 %: {(s0 * crf(.07, 25) + 4110) / e_mean * 1000:.1f}")
    real = np.where(b["year"] <= 20, 70 * (1.02 / 1.025) ** (b["year"] - 1), 45.0)
    lev = fn.pv(real * b["energy"], .05) / fn.pv(b["energy"], .05)
    say(f"levelised real price received at 5 %: {lev:.1f}")
    say(f"no dates at all: {(b['capex'] + 25 * 4270 + 7000) / (25 * e_mean) * 1000:.1f}")


# ----------------------------------------------------------- construction
def build() -> None:
    say("-- construction")
    b = model.run()
    s = b["capex"] * np.array(T["construction"])
    avg = [s[0] / 2, s[0] + s[1] / 2]
    share = b["debt"] / (1.06 * b["capex"])
    say(f"spend {s[0]:,.0f}, {s[1]:,.0f}; average spent {avg[0]:,.0f}, {avg[1]:,.0f}; loan share {share:.3f};"
        f" IDC {avg[0] * share * .06:,.0f} + {avg[1] * share * .06:,.0f} = {b['idc']:,.0f}")
    say(f"fee {b['fee']:,.0f}; DSRA half of {b['ds'][0]:,.0f} = {b['dsra']:,.0f}; uses {b['uses']:,.0f}; extra over capex {b['uses'] - b['capex']:,.0f}")


# ----------------------------------------------------------- debt
def debt() -> None:
    say("-- debt")
    b = model.run()
    say(f"year 1 by hand: revenue {b['revenue'][0]:,.0f}, EBITDA {b['ebitda'][0]:,.0f}, depreciation {b['dep'][0]:,.0f},"
        f" interest {b['interest'][0]:,.0f}, tax {b['tax'][0]:,.0f}")
    say(f"working capital year 1: {b['revenue'][0] * 45 / 365:,.0f} - {b['opex'][0] * 30 / 365:,.0f} = {b['dwc'][0]:,.0f};"
        f" DSCR year 1 without it {(b['cfads'][0] + b['dwc'][0]) / b['ds'][0]:.2f}")
    for nm, k, t in (("P50", 1.0, 1.30), ("P90 1-yr", src.P90_1Y, 1.20), ("P90 10-yr", 280 / P50, 1.20),
                     ("P90 of sigma 3.5 %", 1 - 1.2816 * .035, 1.20)):
        o = model.operating_lines(dict(model.DEFAULT, energy_scale=k))
        cf = (o["revenue"] - o["opex"] - o["repl"])[:15] * 0.93
        say(f"loan the case {nm:18s} supports at {t:.2f}: {fn.pv(cf, .06) / t:,.0f} (energy factor {k:.3f})")
        if nm == "P90 1-yr":
            say(f"  first three years of the sizing cash {cf[:3].round(0).tolist()}, service {(cf[:3] / t).round(0).tolist()}")
    r = model.run(debt=b["debt"], energy_scale=src.P90_1Y)
    say(f"same loan, P90 every year: DSCR min {r['min_dscr']:.2f}, by year " + " ".join(f"{x:.2f}" for x in r["dscr"]))
    csv("ch21-r-dscr.csv", "y,cfads,ds,p50,p90",
        [(k + 1, f"{b['cfads'][k] / 1000:.2f}", f"{b['ds'][k] / 1000:.2f}", f"{b['dscr'][k]:.3f}", f"{r['dscr'][k]:.3f}") for k in range(15)])
    csv("ch21-r-service.csv", "y,int,prin,bal",
        [(k + 1, f"{b['interest'][k] / 1000:.2f}", f"{b['principal'][k] / 1000:.2f}", f"{b['balance'][k] / 1000:.2f}") for k in range(15)])
    # small sculpting example: cash 22, 24.2
    d, i, p, bal = fn.sculpted_debt([22.0, 24.2], 1.10, 0.10)
    say(f"sculpted small: cash 22 and 24.2, DSCR 1.10, 10 %: loan {d:.2f}; service {(i + p).round(2).tolist()}; interest {i.round(2).tolist()};"
        f" principal {p.round(2).tolist()}; annuity loan with service 20: {20 / 1.1 + 20 / 1.21:.2f}")
    say(f"LLCR year 1 {b['llcr'][0]:.2f}, min {b['min_llcr']:.2f}; PV CFADS 15 yr {fn.pv(b['cfads'][:15], .06):,.0f}")
    csv("ch21-r-years.csv", "y,opex,tax,ds,wc,eq",
        [(k + 1, f"{(b['opex'][k] + b['repl'][k] + b['decom'][k]) / 1000:.2f}", f"{b['tax'][k] / 1000:.2f}", f"{b['ds'][k] / 1000:.2f}",
          f"{b['dwc'][k] / 1000:.2f}", f"{(b['cfads'][k] - b['ds'][k]) / 1000:.2f}") for k in range(25)])


# ----------------------------------------------------------- energy 1.14 GWh lower
def energy() -> None:
    say("-- energy 1.14 GWh lower (own loads, ch 17)")
    b = model.run()
    k = (P50 - 1.14) / P50
    a = model.run(debt=b["debt"], energy_scale=k)
    c = model.run(energy_scale=k, sizing_energy=k)
    say(f"base: equity IRR {b['equity_irr'] * 100:.2f}, NPV {b['npv']:,.0f}, min DSCR {b['min_dscr']:.3f}, debt {b['debt']:,.0f}")
    say(f"same loan: IRR {a['equity_irr'] * 100:.2f}, NPV {a['npv']:,.0f}, min DSCR {a['min_dscr']:.3f}")
    say(f"loan resized: debt {c['debt']:,.0f}, IRR {c['equity_irr'] * 100:.2f}, NPV {c['npv']:,.0f}, min DSCR {c['min_dscr']:.3f}")


# ----------------------------------------------------------- battery
def battery() -> None:
    say("-- battery on every basis")
    infl = fn.index(T["inflation"], 25)
    cap = src.capex_total() - src.capex_total(False)
    aug = np.zeros(25)
    aug[7], aug[12] = 600 * infl[7], 600 * infl[12]
    pv = lambda x: fn.pv(x, T["wacc"])
    om, au = pv(160 * infl), pv(aug)
    s70, s50, svc = pv(469 * 1.4 * infl), pv(469 * infl), pv(65.7 * infl)
    say(f"capital {cap:,.0f}; PV O&M {om:,.0f}; PV renewals {au:,.0f}; PV shifting at 50 u prices {s50:,.0f}, at 70 u {s70:,.0f};"
        f" service {svc:,.0f}; growing annuity {pv(infl):.2f}")
    say(f"share of capital repaid: 70 u {(s70 - om - au) / cap * 100:.0f} %, with service {(s70 + svc - om - au) / cap * 100:.0f} %,"
        f" at 50 u {(s50 - om - au) / cap * 100:.0f} %")
    say(f"share of all costs covered: 50 u {s50 / (cap + om + au) * 100:.0f} %, 70 u {s70 / (cap + om + au) * 100:.0f} %")
    year = 13032 * crf(.07, 15) + .02 * 13032
    say(f"ch 19 yearly: {13032 * crf(.07, 15):,.0f} + {.02 * 13032:,.0f} = {year:,.0f}; 375 = {375 / year * 100:.0f} %, 455 = {455 / year * 100:.0f} %")
    say(f"  same with 25 years at real 4.88 %: {13650 * crf(1.075 / 1.025 - 1, 25) + 160:,.0f}")
    say(f"NPV of battery with shifting at 70 u, before tax: {s70 - om - au - cap:,.0f}")
    s0 = model.run(battery=False)
    need = fn.breakeven(lambda x: model.run(extra_revenue=x)["npv"] - s0["npv"], 0, 4000, 0, 1e-2)
    tod = model.run(extra_revenue=656.6)
    b = model.run()
    say(f"S0: NPV {s0['npv']:,.0f}, IRR {s0['equity_irr'] * 100:.2f}, debt {s0['debt']:,.0f}, uses {s0['uses']:,.0f}, equity {s0['equity']:,.0f},"
        f" min DSCR {s0['min_dscr']:.2f}, LLCR {s0['min_llcr']:.2f}, project IRR {s0['project_irr'] * 100:.2f}")
    say(f"NPV difference S1 - S0: flat {b['npv'] - s0['npv']:,.0f}; with shifting 657: {tod['npv'] - s0['npv']:,.0f}")
    say(f"yearly battery revenue for equal NPV: {need:,.0f} k u (year-1 money); shifting gives {656.6 / need * 100:.0f} %")
    # per delivered MWh: 336 cycles x 32 MWh x 0.927
    out = 336 * 32 * 0.927
    say(f"  discharge about {out:,.0f} MWh/yr: needed {need / out * 1000:.0f} u per MWh, shifting {656.6 / out * 1000:.0f}")


# ----------------------------------------------------------- delay
def delay() -> None:
    say("-- delay of one month")
    b = model.run()
    rev = b["revenue"][0] / 12
    opex = 4270 / 12
    interest = b["debt"] * .06 / 12
    epc = b["capex"] * .85
    ld = .0005 * epc * 30
    loss = rev - opex / 2
    need = interest + opex / 2
    say(f"revenue {rev:,.0f}; costs {opex:,.0f}, half goes on {opex / 2:,.0f}; interest {interest:,.0f}")
    say(f"loss against the plan {loss:,.0f}; cash the owner must find {need:,.0f}; first draft added both: {rev + interest + opex / 2:,.0f}")
    say(f"damages {ld:,.0f} a month = {ld / loss * 100:.0f} % of the loss, {ld / need:.1f} x the cash need; cap {.1 * epc:,.0f} = {.1 * epc / ld:.1f} months;"
        f" covers the loss up to {.1 * epc / loss:.1f} months")
    rng = np.random.default_rng(2131)
    n = 100_000
    late = rng.random(n) > .6
    m = np.where(late, np.exp(np.log(3) + .8 * rng.standard_normal(n)), 0.0)
    cost, paid = m * loss, np.minimum(m * ld, .1 * epc)
    kept = np.maximum(cost - paid, 0)
    for nm, x in (("loss", cost), ("damages", paid), ("left with owner", kept)):
        say(f"  {nm:16s} mean {x.mean():,.0f}, P90 {np.percentile(x, 90):,.0f}, P99 {np.percentile(x, 99):,.0f}")
    say(f"  chance that the cap is reached {np.mean(m * ld > .1 * epc) * 100:.1f} %, that a loss is left {np.mean(kept > 0) * 100:.1f} %;"
        f" P99 delay {np.percentile(m, 99):.1f} months")
    eq = b["eq_cash"]
    shifted = np.concatenate([eq[:2], [-12 * need], eq[2:]])
    say(f"one year late, every payment one year later and the owner pays {12 * need:,.0f}: equity IRR {fn.irr(shifted) * 100:.2f} %"
        f" (model shortcut {model.run(debt=b['debt'], delay_years=1)['equity_irr'] * 100:.2f} %)")
    h, e = np.histogram(m[late], bins=np.arange(0, 17, 1))
    csv("ch21-r-delay.csv", "m,share", [(f"{a + .5:.1f}", f"{v / n * 100:.2f}") for a, v in zip(e[:-1], h)])


def misc() -> None:
    say("-- small checks")
    b = model.run()
    say(f"break-even energy 86.1 %: {(1 - .861) / .051:.1f} one-year sigmas, {(1 - .861) / .036:.1f} shared sigmas")
    say(f"lock-up energy 92.5 %: {(1 - .925) / .051:.1f} one-year sigmas")
    say(f"price of year 21: {45 * 1.025 ** 20:.1f}; tariff year 20: {70 * 1.02 ** 19:.1f}; real tariff year 20 {70 * (1.02 / 1.025) ** 19:.1f}")
    say(f"PV over the contract of 3.84 GWh/yr: {3.8374 * fn.pv(70 * fn.index(.02, 20), .075):,.0f}")
    say(f"decommissioning 2,500 in year 25: {b['decom'][-1]:,.0f}; PV today {b['decom'][-1] / 1.075 ** 25:,.0f}")
    say(f"tariff to earn 10 %: 69.5; margin {70 - 69.5:.1f} u")


def main() -> None:
    for f in (small, rates, lcoe, build, debt, energy, battery, delay, misc):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
