"""Studio of Part VIII: the unit transformer of skid S-10.

    python -m companion.ch50.studio

Writes expected/studio.txt and diagrams/data/ch50-r-studio.csv. The network,
the relay settings and the rules are those of chapter 26; prices of chapter 39;
weeks of chapter 49. The transformer's certificate, the prices and the weeks of
the four ways are assumptions of the studio. No result here is an approval.
"""
from __future__ import annotations

import math
from pathlib import Path

from companion.ch26 import lessons as L

ROOT = Path(__file__).resolve().parents[2]
OUT: list[str] = []
S = 5.5                                 # MVA
UK_OLD, BAND, UK = 6.0, 0.10, 4.9       # %
INST, PICK_T = 2200.0, 0.35             # A, s: approved unit relay
RULE, MARGIN, LV_CLEAR = 1.3, 0.25, 0.05
TOP = 2730.0                            # A: least 33 kV fault / 1.5
# weeks of the design calendar
ARRIVE, FOUNDATION, LATEST = 88, 96, 103
DAY = 2.08                              # k u of sales lost per day (ch 39)
PRICE = 116.0                           # k u, one transformer
RATE = 0.01                             # failures a year of one transformer
WAIT_DAYS, SWAP_DAYS = 210, 14          # outage without and with a spare


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float)) else f"{k}={v}" for k, v in kw.items()))


# [start: fault]
def lv_fault(uk: float, units: int = 11, feeder: str = "PVF3", n: int = 3):
    """Fault on 600 V behind the last unit of the feeder, 1,500 MVA grid.
    Returns (grid part, feeder relay, unit relay) in A at 33 kV."""
    xb = L.x_bus(1500)
    zc = L.z_cable(feeder, n) / L.ZB33
    zt = 1j * xb + zc + 1j * uk / S
    own = L.units_of(feeder)
    grid = L.IB33 / abs(zt)
    at_feeder = grid + L.i_conv(units - own) * xb / abs(zt)
    at_unit = at_feeder + L.i_conv(own - 1) * abs(1j * xb + zc) / abs(zt)
    return grid, at_feeder, at_unit


def checks(uk: float, inst: float = INST, t_unit: float = PICK_T, units: int = 11) -> dict:
    """The rules of chapter 26 for one impedance. True means 'kept'."""
    _, f, u = lv_fault(uk, units)
    ratio, margin = inst / u, L.t("feeder", f) - t_unit
    return dict(ratio=ratio, margin=margin, ratio_ok=ratio >= RULE,
                margin_ok=margin >= MARGIN, below_ok=t_unit >= LV_CLEAR + MARGIN,
                top_ok=inst <= TOP)
# [end: fault]


def in_band(uk: float) -> bool:
    return abs(uk / UK_OLD - 1) <= BAND + 1e-12


def force(uk: float, proven: float) -> float:
    """Force on the windings against a proven design; grid impedance left out."""
    return (proven / uk) ** 2


def mvar_gain(uk: float) -> float:
    """Mvar saved in the transformer itself at rated current."""
    return (UK_OLD - uk) / 100 * S


def least_impedance() -> float:
    lo, hi = 4.0, 6.0
    for _ in range(50):
        m = (lo + hi) / 2
        c = checks(m)
        lo, hi = (lo, m) if c["ratio_ok"] and c["margin_ok"] else (m, hi)
    return hi


def spare_risk(weeks: float) -> tuple[float, float]:
    """(probability of a failure among ten while no spare is there, k u)."""
    p = 10 * RATE * weeks / 52
    return p, p * (WAIT_DAYS - SWAP_DAYS) * DAY


def late(week: float) -> float:
    return max(0.0, week - LATEST) * 7 * DAY


def ways() -> dict:
    """k u for the whole project, whoever pays; and the week of readiness."""
    out = {}
    out["accept"] = (-0.08 * PRICE, ARRIVE + 1)
    out["new settings"] = (-0.08 * PRICE + 12 + 15, ARRIVE + 1 + 14)
    p, risk = spare_risk(30)
    out["site spare"] = (22 + risk, ARRIVE + 1 + 4)
    w = ARRIVE + 1 + 28
    out["send back"] = (18 + late(w), w)
    return out


def main() -> None:
    zb = 33 ** 2 / S
    xs = L.x_bus(1500) * L.ZB33
    zc = L.z_cable("PVF3")
    say("band", lo=UK_OLD * .9, hi=UK_OLD * 1.1, dev=100 * (UK / UK_OLD - 1), old_ohm=.06 * zb, new_ohm=UK / 100 * zb)
    say("source", bus=xs, cable_r=zc.real, cable_x=zc.imag, phase_v=L.E33)
    for uk in (UK, 5.4, 6.0, 6.1, 6.6):
        for units in (11, 22):
            g, f, u = lv_fault(uk, units)
            c = checks(uk, units=units)
            say(f"uk {uk} units {units}", grid=g, feeder=f, unit=u, t=L.t("feeder", f), need=RULE * u, **c)
    say("by hand", grid=L.E33 / abs(complex(zc.real, xs + zc.imag + UK / 100 * zb)),
        rest_feeder=lv_fault(UK)[1] - lv_fault(UK)[0], rest_unit=lv_fault(UK)[2] - lv_fault(UK)[1])
    say("least impedance", uk=least_impedance())
    say("new settings", **checks(UK, 2350, .30))
    say("new settings, coupler closed", **checks(UK, 2350, .30, 22))
    say("force", against_test=force(UK, 5.9), against_edge=force(UK, 5.4), current=100 / UK, tested=100 / 5.9)
    say("mvar", gain=mvar_gain(UK), of_short=100 * mvar_gain(UK) / 10.4)
    say("spare", p=100 * spare_risk(30)[0], ku=spare_risk(30)[1], one=(WAIT_DAYS - SWAP_DAYS) * DAY)
    for k, (ku, w) in ways().items():
        say(f"way {k}", ku=ku, week=w, float_weeks=LATEST - w)
    fail = late(ways()["new settings"][1] + 4) + 22 + spare_risk(30)[1]
    a, c = ways()["new settings"][0], ways()["site spare"][0]
    say("new settings if the proof fails", late=late(107), more=fail, equal_p=100 * (c - a) / fail)
    rows = ["uk,relay,feeder,force"]
    for i in range(23):
        uk = 4.4 + i * .1
        k = checks(uk)
        rows.append(f"{uk:.1f},{RULE / k['ratio']:.4f},{MARGIN / k['margin']:.4f},{force(uk, 5.4):.4f}")
    (ROOT / "diagrams/data/ch50-r-studio.csv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    text = "\n".join(OUT) + "\n"
    (Path(__file__).parent / "expected/studio.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
