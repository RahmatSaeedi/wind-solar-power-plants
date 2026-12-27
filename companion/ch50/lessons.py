"""Chapter 50, all numbers of the rewritten lessons in one run.

    python -m companion.ch50.lessons

Writes companion/ch50/expected/lessons.txt and the figure data
diagrams/data/ch50-r-*.csv. Values of earlier chapters are imported from
their own programs, never typed again. All test readings are synthetic.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm
from scipy.stats import t as student

from companion.ch20 import examples_a as ea20
from companion.ch26 import lessons as l26
from companion.ch28 import targets as t28
from companion.ch32 import lessons as l32
from companion.ch50 import sources as src
from companion.ch50.examples_i import check_rows
from companion.ch50.common import EXPECTED, csv
from plantp import control, performance, protection, pvcell
from plantp import commissioning as cm

OUT: list[str] = []


def say(name: str, /, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}" for k, v in kw.items()))


# ---------------------------------------------------------------- B: bands
STRINGS = 10 * 21 * 20            # chapter 10: blocks x combiners x strings


# [start: band]
def false_alarm(band: float, sd: float) -> float:
    """Share of healthy items whose reading leaves +-band."""
    return 2 * norm.sf(band / sd)


def missed(shift: float, band: float, sd: float) -> float:
    """Share of items with the fault (reading moved by -shift) that
    still fall inside +-band."""
    return norm.cdf((shift + band) / sd) - norm.cdf((shift - band) / sd)
# [end: band]


def bands() -> None:
    shift = 100 / 26
    say("one module short", pct=shift)
    for sd, band in ((1., 3.), (1., 2.), (.5, 2.)):
        say(f"band {band} sd {sd}", false=100 * false_alarm(band, sd), alarms=STRINGS * false_alarm(band, sd),
            missed=100 * missed(shift, band, sd))
    x = np.arange(-6, 4.01, .1)
    csv("ch50-r-band.csv", "x,good,bad", [(f"{v:.1f}", f"{norm.pdf(v):.4f}", f"{norm.pdf(v + shift):.4f}") for v in x])


# [start: guard]
def guard(limit: float, u: float, upper: bool = True) -> float:
    """Reading that still proves the limit when its uncertainty is u."""
    return limit - u if upper else limit + u
# [end: guard]


def instruments() -> None:
    say("joint 20 uohm", u1=guard(20, 1), u4=guard(20, 4), r1=20 / 1, r4=20 / 4)
    say("bank margin", ratio=.2 / .4)


# -------------------------------------------------------------- B: strings
G, TC, N = 820., 45., 26
BAD_R = 2.0                       # ohm, extra series resistance of one bad connector


def cond(g=G, t=TC) -> pvcell.SDM:
    return pvcell.at_conditions(pvcell.fit(pvcell.PVM_550_DS), g, t, pvcell.PVM_550_DS.alpha_isc)


def string_curve(r_extra: float = 0., g: float = G, t: float = TC, weak: float = 1.):
    m = cond(g, t)
    i = np.linspace(0, m.isc * .9995, 1500)
    v = N * m.v(i) - r_extra * i
    k = int(np.argmax(v * i))
    return v, i, float(v[k] * i[k]), float(v[k]), float(i[k])


def strings() -> None:
    ds, m = pvcell.PVM_550_DS, cond()
    a = pvcell.fit(ds).a * (TC + 273.15) / 298.15
    v1 = ds.voc * (1 - .0027 * 20)
    say("voc by hand", stc=ds.voc, warm=v1, a=a, dv=a * math.log(.82), v=v1 + a * math.log(.82),
        string=26 * (v1 + a * math.log(.82)), model=N * m.voc, stc_string=N * ds.voc)
    say("isc by hand", i=ds.isc * .82 * (1 + .00048 * 20), model=m.isc)
    say("one module", v=N * m.voc / 26)
    for k in ("S01", "S03", "S05", "S07", "S11"):
        v, i = src.STRINGS[k]
        say(f"record {k}", v=v, i=i, dv=v - N * m.voc, modules=(N * m.voc - v) / m.voc, di=100 * (i / m.isc - 1),
            verdict=cm.string_check(v, i, N * m.voc, m.isc, N))
    v, i, p, vm, im = string_curve()
    vb, ib, pb, vmb, imb = string_curve(BAD_R)
    say("curve", p=p, vm=vm, im=im, p_bad=pb, vm_bad=vmb, im_bad=imb, loss=p - pb, pct=100 * (1 - pb / p),
        heat=imb ** 2 * BAD_R, voc=vb[0], isc=ib[-1])
    fac = 1000 / G / (1 - .0035 * (TC - 25))
    say("to stc", fac=fac, p=p * fac, bad=pb * fac, name=N * 550, share=100 * p * fac / (N * 550),
        share_bad=100 * pb * fac / (N * 550), g_err=1.5, t_err=2 * .35, both=math.hypot(1.5, .7))
    csv("ch50-r-iv.csv", "v,i,vb,ib", [(f"{v[k]:.1f}", f"{i[k]:.3f}", f"{vb[k]:.1f}", f"{ib[k]:.3f}")
                                      for k in range(0, 1500, 25)] + [("0", f"{m.isc:.3f}", "0", f"{m.isc:.3f}")])


# measured P at the maximum point of 20 strings of one combiner, % of model (all carried to 25 C)
FAMILY = [97.6, 97.9, 97.4, 98.0, 97.7, 97.8, 97.5, 97.7, 98.1, 97.6,
          97.8, 97.3, 95.5, 97.9, 97.7, 97.6, 97.8, 97.5, 97.7, 97.9]


def family() -> None:
    x = np.array(FAMILY)
    med = float(np.median(x))
    mad = float(np.median(abs(x - med)))
    z = (x - med) / (1.4826 * mad)
    say("family", median=med, mad=mad, worst=x.min(), k=int(x.argmin()) + 1, z=z.min(),
        others=float(np.delete(z, x.argmin()).min()), sd=x.std(ddof=1))
    csv("ch50-r-family.csv", "k,p", [(k + 1, v) for k, v in enumerate(FAMILY)])


# [start: insulation]
def ir_norm(r_mohm: float, km: float, t_c: float, ref_c: float = 20., per: float = 10.) -> float:
    """Insulation resistance carried to 1 km and ref_c; it halves for
    every `per` kelvin (teaching rule, the cable maker gives the real one)."""
    return r_mohm * km * 2 ** ((t_c - ref_c) / per)
# [end: insulation]


def insulation() -> None:
    say("cable A", now=ir_norm(900, 1.2, 30), length=900 * 1.2)
    say("cable B", now=ir_norm(2400, .6, 15), length=2400 * .6)
    say("cable B before", now=ir_norm(1900, .6, 25))
    say("parallel strings", twenty=1 / (20 / 120), one_bad=1 / (19 / 120 + 1 / 3.1))
    low = [k for k in cm.below(src.IR, src.IR_LIMIT)]
    say("insulation records", low=low, n=len(src.IR))


# --------------------------------------------------------------- B: relay
def relay() -> None:
    f, inc = l26.FEEDER, l26.INCOMER
    t = protection.trip_time
    for mult in (2, 5, 10):
        i = mult * f["pickup"]
        now, old = t(i, f["pickup"], f["tms"]), t(i, f["pickup"], .25)
        tol = max(.05 * now, .03) + .01 * now
        say(f"relay x{mult}", approved=now, in_relay=old, tol=tol, inc=t(i, inc["pickup"], inc["tms"]) if i > inc["pickup"] else -1)
    ib = l26.ik_bus(1000)
    own = l26.i_conv(11 - l26.units_of("WS1"))
    i_f, i_i = ib + own, ib
    say("bus fault", grid=ib, own=own, feeder=t(i_f, 500, .10), wrong=t(i_f, 500, .25), incomer=t(i_i, 1600, .12))
    say("margins", right=t(i_i, 1600, .12) - t(i_f, 500, .10), wrong=t(i_i, 1600, .12) - t(i_f, 500, .25))


# --------------------------------------------------------------- C: phase
E33 = 33 / math.sqrt(3)


# [start: phase]
def across(order=(0, 1, 2), shift_deg: float = 0., k: float = 1.) -> list[float]:
    """Voltage (kV) between the two sides of an open 33 kV coupler, phase
    by phase. Side B carries phase order[j] of side A on contact j, turned
    by shift_deg and scaled by k."""
    a = [E33 * np.exp(-2j * math.pi * j / 3) for j in range(3)]
    turn = k * np.exp(1j * math.radians(shift_deg))
    return [float(abs(a[j] - turn * a[order[j]])) for j in range(3)]
# [end: phase]


# [start: hvswap]
def across_hv(order=(0, 2, 1)) -> list[float]:
    """The same three readings when phases are exchanged on the 132 kV side
    of a YNd11 transformer: each 33 kV phase is the difference of two
    phases of the high-voltage side."""
    hv = [np.exp(-2j * math.pi * j / 3) for j in range(3)]
    low = lambda v: [E33 * (v[j] - v[(j + 1) % 3]) / math.sqrt(3) for j in range(3)]
    a, b = low(hv), low([hv[j] for j in order])
    return [float(abs(x - y)) for x, y in zip(a, b)]
# [end: hvswap]


def phases() -> None:
    say("phase to earth", v=E33)
    for name, kw in (("right", {}), ("two swapped", dict(order=(1, 0, 2))), ("all moved on", dict(order=(1, 2, 0))),
                     ("30 deg", dict(shift_deg=30)), ("60 deg", dict(shift_deg=60)), ("ratio +1.25 %", dict(k=1.0125))):
        say(f"across {name}", v="/".join(f"{x:.2f}" for x in across(**kw)))
    for o in ((1, 0, 2), (0, 2, 1), (2, 1, 0)):
        say(f"across swap at 132 kV {o}".replace(",", ""), v="/".join(f"{x:.2f}" for x in across_hv(o)))
    # hidden: main circuit moved on, and the voltage transformer of side B wired moved back
    say("hidden", seen="0/0/0", real="/".join(f"{x:.1f}" for x in across((1, 2, 0))))
    say("tap", ratio=4 * (1 - .0125), pct=100 * (3.95 / 4 - 1), volts=100 * E33 * .0125)


def differential() -> None:
    x = .2 / (2 - .3)
    say("reversed ct", x=x, mva=63 * x, twice=63 * .30 / 1.70)
    for p in (2, 5, 20):                # power factor 1
        s = p / 63
        say(f"diff at {p} MW", x=s, seen=2 * s, limit=.2 + .3 * s, trips=2 * s > .2 + .3 * s)
    csv("ch50-r-diff.csv", "x,rev,lim", [(f"{v:.3f}", f"{2 * v:.3f}", f"{.2 + .3 * v:.3f}") for v in np.arange(0, .301, .02)])


def thermal() -> None:
    full = 72.
    for share in (.25, .5, .75, .9):
        say(f"survey at {share}", rise=full * share ** 2, back=1 / share ** 2, err=2 / share ** 2,
            limit_like=(20 / 62) * full * share ** 2)
    say("joint limit rise", at_full=20 / 62 * full, share_for=(math.sqrt(2 / (20 / 62 * full))))
    for r in (20, 30, 62):
        say(f"joint {r} uohm", full=full * r / 62, quarter=full * r / 62 / 16)
    say("quarter reading carried", rise=4.5 * 16, err=32, least=72 - 32)
    say("joint watts", w=1323 ** 2 * 62e-6, limit=1323 ** 2 * 20e-6)
    r = np.array([12, 13, 12, 14, 13, 12, 15, 13], float)
    now = np.array([12, 13, 13, 14, 13, 12, 19, 13], float)
    say("factory to site", change=100 * (now / r - 1).max(), k=int((now / r).argmax()) + 1)


# ------------------------------------------------------------- D: control
def step() -> None:
    dt = .002
    keep = {}
    for d in (0.3, .5, .9, 1.0):
        y = np.asarray(ea20.delayed_loop(1.5, .8, 2., d, dt=dt, n=15000), float)
        t = np.arange(1, len(y) + 1) * dt
        out = np.where(abs(y - 1) > .02)[0]
        say(f"loop delay {d}", over=100 * (y.max() - 1), t_peak=t[int(y.argmax())], settle=t[out[-1]] if len(out) else 0,
            t10=t[int(np.argmax(y > .1))], t90=t[int(np.argmax(y > .9))])
        keep[d] = y
    csv("ch50-r-step.csv", "t,good,slow", [(f"{k * dt:.2f}", f"{60 + 5 * keep[.3][k]:.3f}", f"{60 + 5 * keep[.9][k]:.3f}")
                                          for k in range(0, 7500, 50)])
    y = keep[.9]                       # what a two-second sampler shows of the slow loop
    peaks = [100 * (y[k0::1000].max() - 1) for k0 in range(0, 1000, 50)]
    say("two-second samples", lowest=min(peaks), highest=max(peaks))
    say("ramped", minutes=30 / 10, share=100 * .9 / 180, lag_mw=.6 * 10 / 60)


DF = np.array([.06, .10, .14, .18, .22, .26, .30, .34])       # Hz above 50, simulated input to the controller
DP = np.array([-2.3, -3.9, -6.8, -8.3, -11.1, -12.6, -15.2, -16.8])   # MW, change of plant power


# [start: regress]
def line(x, y) -> tuple[float, float, float]:
    """Least squares: slope, intercept and the standard error of the slope."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = x - x.mean()
    b = float((dx * y).sum() / (dx ** 2).sum())
    a = float(y.mean() - b * x.mean())
    s = math.sqrt(((y - a - b * x) ** 2).sum() / (len(x) - 2))
    return b, a, s / math.sqrt(float((dx ** 2).sum()))
# [end: regress]


def droop() -> None:
    b, a, se = line(DF, DP)
    want = [float(control.droop_power(d, 110., .04, .02)) for d in DF]
    k = float(student.ppf(.975, len(DF) - 2))
    s = se * math.sqrt(float(((DF - DF.mean()) ** 2).sum()))
    s0 = s / -b * math.sqrt(1 / len(DF) + (-a / b - DF.mean()) ** 2 / float(((DF - DF.mean()) ** 2).sum()))
    say("droop fit", slope=b, se=se, intercept=a, dead=-a / b, droop=100 * 110 / 50 / -b,
        factor=k, u_slope=k * se, u_dead=k * s0,
        lo=100 * 110 / 50 / (-b + k * se), hi=100 * 110 / 50 / (-b - k * se), xbar=DF.mean(), ybar=DP.mean(),
        sxx=((DF - DF.mean()) ** 2).sum(), sxy=((DF - DF.mean()) * DP).sum())
    say("droop design", slope=-110 / (.04 * 50), at=";".join(f"{w:.1f}" for w in want))
    say("one point", droop=100 * (.10 / 50) / (3.9 / 110), rms=float(np.sqrt(np.mean((DP - np.array(want)) ** 2))))
    csv("ch50-r-droop.csv", "df,dp,fit", [(d, p, f"{a + b * d:.2f}") for d, p in zip(DF, DP)])


# ---------------------------------------------------- D: reactive power
DAY_E = 1.01                       # per unit at the point of connection on the test day
MEAS_Q, U_METER, U_MODEL = 22.6, .4, .8


OLD, NEW = 1.04, 1.045             # tap-changer target, pu: before and after the banks (chapter 28)
FINE = [float(e) for e in np.linspace(.90, 1.05, 61)]


def poc(e: float, target: float, bank=(0, 0), derate: float = 1., mw: float = 100.) -> dict:
    """One steady state of chapter 28's model: Mvar at the point of
    connection, 33 kV bus, tap and the highest unit terminal."""
    tap, r = t28.hold(e, .33, target, derate, bank, mw)
    return dict(q=float(r["poc"].imag), v33=float(r["v"][2]), tap=float(tap[0]), vu=float(max(r["vu"])))


def reactive() -> dict:
    k = math.tan(math.acos(.95))
    need = 100 * k
    say("needed", q=need)
    day = poc(DAY_E, OLD)
    say("day test", predicted=day["q"], measured=MEAS_Q, diff=MEAS_Q - day["q"], u=math.hypot(U_METER, U_MODEL),
        v33=day["v33"], tap=day["tap"])
    out = {}
    for name, tg, bank, der, mw in (
            ("none", OLD, (0, 0), 1., 100.), ("none hot", OLD, (0, 0), .9, 100.),
            ("none 83 MW", OLD, (0, 0), 1., 83.), ("none hot 83 MW", OLD, (0, 0), .9, 83.),
            ("one bank", OLD, (5, 0), 1., 100.),
            ("banks new target", NEW, (6, 6), 1., 100.), ("banks old target", OLD, (6, 6), 1., 100.),
            ("banks aged hot new target", NEW, (5.7, 5.7), .9, 100.), ("banks aged hot old target", OLD, (5.7, 5.7), .9, 100.)):
        r = [poc(e, tg, bank, der, mw) for e in FINE]
        q = [x["q"] for x in r]
        j = int(np.argmin(q))
        out[name] = r
        say(f"61 voltages, {name}", least=q[j], at=FINE[j], need=mw * k, below=sum(x < mw * k for x in q), short=mw * k - q[j],
            terminal=max(x["vu"] for x in r))
    for e in (DAY_E, 1.00, .995):
        a, b, c = poc(e, NEW, (6, 6)), poc(e, OLD, (6, 6)), poc(e, NEW, (6, 5))
        say(f"retest at {e}", right=a["q"], v_right=a["v33"], tap_right=a["tap"], old=b["q"], v_old=b["v33"], tap_old=b["tap"],
            can_out=c["q"], v_can=c["v33"])
    same = sum(abs(a["q"] - b["q"]) < .01 for a, b in zip(out["banks new target"], out["banks old target"]))
    say("same reading with both targets", n=same, of=len(FINE))
    h1, h0 = poc(DAY_E, NEW, (5.7, 5.7), .9), poc(DAY_E, OLD, (5.7, 5.7), .9)
    say("aged and hot at 1.01", new=h1["q"], old=h0["q"])
    worst = min(x["q"] for x in out["none"])
    say("pf at what p", p=worst / k)
    csv("ch50-r-scan.csv", "e,q", [(f"{e:.4f}", f"{x['q']:.2f}") for e, x in zip(FINE, out["banks aged hot old target"])])
    csv("ch50-r-scan2.csv", "e,q", [(f"{e:.4f}", f"{x['q']:.2f}") for e, x in zip(FINE, out["banks aged hot new target"])])
    csv("ch50-r-q.csv", "e,none", [(f"{e:.4f}", f"{x['q']:.2f}") for e, x in zip(FINE, out["none"])])
    four = [(e, poc(e, OLD, (5.7, 5.7), .9)["q"]) for e in (.90, .95, 1., 1.05)]
    csv("ch50-r-four.csv", "e,q", [(e, f"{q:.2f}") for e, q in four])
    return out


# ------------------------------------------------------- D: link, telemetry
def link() -> None:
    for p in (-10, 0, 25, 60, 100):
        ma = 4 + 16 * (p + 10) / 130
        shown = -10 + 120 * (ma - 4) / 16
        say(f"scale {p}", ma=ma, shown=shown, err=p - shown)
    say("local limits", total=27.3 + 22.7)


def telemetry() -> None:
    want, got = 151_200, 148_725
    miss = want - got
    per_h = want / 168
    say("telemetry", share=100 * got / want, missing=miss, hours=miss / per_h, allowed_h=.01 * 168, gap=2 * per_h,
        rest_min=(miss - 2 * per_h) / per_h * 60, without_gap=100 * (got + 2 * per_h) / want)
    p7 = math.exp(-7 / 30)
    say("one week", none=100 * p7, month=100 * (1 - 2 / 720), week_gap=100 * (1 - 2 / 168), weeks=math.log(.05) / -(7 / 30))


# --------------------------------------------------------------- D: ramp
def ramp() -> None:
    say("cloud", mw_per_min=30 / 84 * 60, export=30 - 10 * 84 / 60, half=15 / (15 / 60))


# ------------------------------------------------------------- E: PR test
PR_DAYS = [   # sun on the plane kWh/m2, AC energy MWh, data share, mean module temperature C
    (7.1, 353.2, 1.00, 44), (6.8, 342.4, 1.00, 38), (3.2, 168.4, .99, 29), (7.3, 356.0, 1.00, 47), (7.2, 355.8, .97, 45),
    (6.9, 332.3, .82, 43), (7.0, 351.0, 1.00, 39), (7.4, 362.0, 1.00, 48), (7.2, 360.8, 1.00, 41), (7.1, 348.1, 1.00, 46)]
PDC = 60.06                        # MW, chapter 10


def day_pr(d) -> float:
    return d[1] / (PDC * d[0])


def pr25(d) -> float:
    return performance.pr_temperature(day_pr(d), d[3])


def pr43(d) -> float:
    """Carried to the contract's module temperature, 43 C (teaching value)."""
    return pr25(d) * (1 - .0035 * 18)


def pr_test() -> dict:
    ok = [d for d in PR_DAYS if d[2] >= .95]
    e, h = sum(d[1] for d in ok), sum(d[0] for d in ok)
    raw = np.array([day_pr(d) for d in ok])
    cor = np.array([pr43(d) for d in ok])
    cs, rs = 100 * cor.std(ddof=1) / cor.mean(), 100 * raw.std(ddof=1) / raw.mean()
    say("pr days", raw=";".join(f"{x:.3f}" for x in raw), cor=";".join(f"{x:.3f}" for x in cor))
    say("pr", e=e, h=h, pr=e / (PDC * h), mean=raw.mean(), raw_scatter=rs, cor_scatter=cs, day6=day_pr(PR_DAYS[5]),
        with6=(e + PR_DAYS[5][1]) / (PDC * (h + 6.9)), pr43=cor.mean())
    return dict(pr=float(cor.mean()), raw=float(e / (PDC * h)))


# [start: days]
def pr_u(n: int, u_same: float, s_day: float) -> float:
    """Expanded uncertainty (k = 2) of the mean of n days, in per cent:
    u_same is common to all days, s_day differs from day to day."""
    return 2 * math.sqrt(u_same ** 2 + s_day ** 2 / n)


def days_needed(margin: float, u_same: float, s_day: float) -> float:
    """Days until the expanded uncertainty equals the margin (inf: never)."""
    left = (margin / 2) ** 2 - u_same ** 2
    return s_day ** 2 / left if left > 0 else math.inf
# [end: days]


def how_many() -> None:
    both = pr_test()
    pr, raw = both["pr"], both["raw"]
    for k in (1., 2.):                 # module thermometer, expanded 2 K and 4 K
        u = 2 * math.sqrt(.9 ** 2 + (k * .35) ** 2 + .45 ** 2 / 9)
        say(f"thermometer {2 * k:.0f} K", u=u, low=pr * (1 - u / 100))
    for g in (.81, .815):
        m = 100 * (pr - g) / pr
        m_raw = 100 * (raw - g) / raw
        say(f"raw guarantee {g}", margin=m_raw, days=days_needed(m_raw, .9, 2.35), low=raw * (1 - pr_u(9, .9, 2.35) / 100))
        say(f"guarantee {g}", margin=m, **{f"n{s}": days_needed(m, .9, s) for s in (.45, 2.35)}, n_better=days_needed(m, .6, .45))
    for n in (1, 4, 9, 16, 30, 100):
        say(f"u of {n} days", u=pr_u(n, .9, 2.35), low=pr * (1 - pr_u(n, .9, 2.35) / 100), better=pr_u(n, .9, .45))
    csv("ch50-r-days.csv", "n,u,b,floor", [(n, f"{pr_u(n, .9, 2.35):.3f}", f"{pr_u(n, math.hypot(.9, .35), .45):.3f}", 1.8)
                                          for n in range(1, 61)])


# ------------------------------------------------------- F: fire, drills, UPS
BATTERY_CAUSE = "smoke, battery container"      # only in the alternative plan


def fire() -> None:
    for name, keep in (("base", lambda c: c != BATTERY_CAUSE), ("battery", lambda c: c == BATTERY_CAUSE)):
        rows = {c: v for c, v in src.CANDE.items() if keep(c)}
        share, miss = cm.cause_effect(rows, src.TESTED)
        n = sum(len(v) for v in rows.values())
        say(f"fire pairs {name}", n=n, tested=n - len(miss), share=100 * share, which=str(miss).replace(",", ";"))
    say("chain of four", p=.98 ** 4 * 100)


# [start: tree]
def call_tree(people: int, calls: int, minutes: float) -> tuple[int, float, float]:
    """Rounds and minutes until everybody is reached when each person who
    knows calls `calls` others one after another; and one person alone."""
    reached, know, rounds = 0, 1, 0
    while reached < people:
        know *= calls
        reached += know
        rounds += 1
    return rounds, rounds * calls * minutes, people * minutes
# [end: tree]


def drills() -> None:
    d = {k: l32.drive(v) for k, v in l32.reach().items()}
    say("drive", **{k.replace(" ", "_"): v for k, v in d.items()})
    say("rescue", day=l32.rescue(l32.drive(l32.turbine_roads()["T07"])), night=l32.rescue(l32.HOME_TEAM), two=2 + 1 + 15 + 10,
        ambulance=10 + 35 + 10)
    r, t, alone = call_tree(12, 3, 4.)
    say("call tree", people=12, rounds=r, tree=t, alone=alone, lost=1 + 3)
    say("fire service", expected=57, measured=41 + 15 + 12, over=68 - 57)


# [start: ups]
def runtime(t1: float, p1: float, p2: float, k: float = 1.15) -> float:
    """Battery run time at load p2 from a test of t1 hours at load p1;
    k > 1 because a fast discharge gives less (teaching exponent)."""
    return t1 * (p1 / p2) ** k
# [end: ups]


def ups() -> None:
    full = 1.0                         # chapter 23: 25 kW for one hour; 25 / 0.92 = 27 kWh inside the battery
    say("ups", new_at_25=60 * full, expect_at_8=runtime(full, 25, 8), measured=3.2, kwh=3.2 * 8, naive=60 * 3.2 * 8 / 25,
        carried=60 * runtime(3.2, 8, 25), share=100 * 3.2 / runtime(full, 25, 8))
    say("transfer", mean=sum(src.TRANSFER['measured_s']) / 4, worst=max(src.TRANSFER['measured_s']),
        p_seen=100 * (1 - .75 ** 3), p_miss=100 * .75 ** 3)


# ------------------------------------------------------------- G: handover
def punch() -> None:
    n, rows = src.PUNCH_OPEN_START, []
    rows.append((9, n))
    for w, (o, c) in src.PUNCH50.items():
        n += o - c
        rows.append((w, n))
    net = (rows[-4][1] - rows[-1][1]) / 3
    last = rows[-2][1] - rows[-1][1]
    say("punch net by week", three=";".join(str(rows[k - 1][1] - rows[k][1]) for k in (-3, -2, -1)), weeks_at_last=n / last)
    say("punch", left=n, net=net, weeks=n / net, closed3=(38 + 31 + 26) / 3, naive=n / ((38 + 31 + 26) / 3))
    a = [6, 5, 5, 4, 4, 4, 4]
    csv("ch50-r-punch.csv", "w,all,a", [(w, k, x) for (w, k), x in zip(rows, a)])


def handover() -> None:
    out = check_rows()
    say("handover rows", n=len(src.HANDOVER_ROWS), out=str({k: len(v) for k, v in out.items()}).replace(",", ";"))
    say("restore", first=11.5, two=6.2, limit=8)
    say("weighted", now=1301 / 15, without_tests=1200 / 15)


def rte() -> None:
    say("round trip", in_mwh=41.8, out=35.4, aux=1.1, at_meter=100 * 35.4 / 41.8, with_aux=100 * 35.4 / (41.8 + 1.1),
        promised=86, short=86 - 100 * 35.4 / 42.9)
    say("reserve", room=.8 * 40.13, half=.5 * .8 * 40.13)


def earth() -> None:
    say("earth grid", design=1.46, now=1.71 * .93, by_design=1.71 * .86, bound=1.74, bound_now=1.74 * .93 / .86)


def requirements() -> None:
    kinds = {}
    for k, (_, r) in src.GRID_TESTS.items():
        kinds.setdefault(r, []).append(k[-3:])
    say("grid requirements", n=len(src.GRID_TESTS), **{str(k): "/".join(v) for k, v in kinds.items()})
    done = sum(v is True for v in src.PREREQ.values())
    say("conditions of energising", done=done, n=len(src.PREREQ), share=100 * done / len(src.PREREQ))


def shifts() -> None:
    say("one seat round the clock", people=8760 / 1804)


def main() -> None:
    OUT.clear()
    for f in (bands, instruments, strings, family, insulation, relay, phases, differential, thermal, step, droop,
              reactive, link, telemetry, ramp, pr_test, how_many, fire, drills, ups, punch, handover, rte, earth, requirements, shifts):
        OUT.append(f"# {f.__name__}")
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
