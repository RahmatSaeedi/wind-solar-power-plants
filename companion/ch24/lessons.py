"""Chapter 24 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet CB-001.

    python -m companion.ch24.lessons

Writes expected/lessons.txt and diagrams/data/ch24-r-*.csv. The first-draft
programs stay as they were (chapters 30, 46, 56, 59 and appendix X use them).
Corrected here:
- section lengths, hourly wind and money basis are those of chapter 18
  (70 u/MWh, 7 %, 25 years, 2 % upkeep);
- the outer diameter of the cable is 121 mm in the thermal circuit (75 mm in
  the first draft, against 121 mm in its own cable schedule);
- an overload heats the cable in hours but the soil in weeks: two parts;
- the conductor of the 132 kV line is cooled as in the usual correlation for
  thin round wires; the first draft used one for flat plates;
- a cross-country fault cannot exceed the two-phase fault of the bus;
- the sag at the hottest conductor sets the tower, not the everyday sag.
Teaching values A-321 to A-325. Nothing here is a recommended design.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.special import exp1

from companion.ch15 import sources as s15
from companion.ch18 import lessons as l18
from companion.ch24 import sources as src
from companion.ch24.common import DATA, EXPECTED
from companion.ch24.lab_d import DIAM_MM
from plantp import cables as cb

OUT: list[str] = []
S3 = math.sqrt(3)
AL = 0.00403
W = 2 * math.pi * 50
SKIN = {240: 1.0, 400: 1.01, 630: 1.02}
WS = {1: (1.88, 1.20, 0.60, 0.60), 2: (1.71, 0.60, 1.20, 0.60),
      3: (1.97, 0.60, 0.60, 1.70)}                     # km, chapter 18
FAC = list(src.FACTORS.values())
FTOT = float(np.prod(FAC))
GRID_KA, BOTH_KA = 9.82, 12.5       # coupler closed, 1,500 MVA (chapter 23)
PRICE, YEARLY = l18.PRICE, l18.YEARLY


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.5g}" if isinstance(v, (float, np.floating))
                              else str(v) for v in row) + "\n")


def amp(mw: float, kv: float = 33.0, pf: float = 0.95) -> float:
    return 1000 * mw / (S3 * kv * pf)


def r90(mm: int) -> float:
    """Ohm per km at 90 C with skin effect."""
    return cb.r_at(src.MV_CABLES[mm]["r20"], 90, AL, SKIN[mm])


# ---------------------------------------------------------------- A cable
def resistance() -> None:
    for t in (20, 40, 65, 90):
        r = cb.r_at(0.125, t, AL)
        say(f"240 mm2 at {t} C", r=r, ratio=r / 0.125)
    say("rho", al=0.125e-3 * 240, cu=0.0754e-3 * 240)
    # same resistance: copper against aluminium, 8.89 and 2.70 g/cm3
    say("al for cu", area=2.82 / 1.724, mass=2.82 / 1.724 * 2.70 / 8.89)
    for name, r, ks in (("630 Al", 0.0469e-3 * 1.282, 1.0), ("1000 Cu", 2.3e-5, 1.0),
                        ("1000 Cu in segments", 2.3e-5, 0.435)):
        x2 = 8 * math.pi * 50 / r * 1e-7 * ks
        say(f"skin {name}", extra=100 * x2 ** 2 / (192 + 0.8 * x2 ** 2))


def t_soil(rho: float, depth: float, mm: int = 630) -> float:
    """K m/W between the cable's surface and the open ground."""
    return rho / (2 * math.pi) * math.log(4 * depth / (DIAM_MM[mm] / 1000))


def t_mut(rho: float, depth: float, s: float) -> float:
    return rho / (2 * math.pi) * math.log(math.hypot(2 * depth, s) / s)


def t_int(mm: int) -> float:
    """Internal resistance that reproduces the catalogue rating."""
    d = src.MV_CABLES[mm]
    return 70 / (3 * d["i0"] ** 2 * r90(mm) / 1000) - t_soil(1.0, 0.8, mm)


def amps(mm: int, dt: float, t_out: float) -> float:
    return math.sqrt(dt / (3 * r90(mm) / 1000 * (t_int(mm) + t_out)))


def thermal() -> None:
    for mm in (240, 400, 630):
        i0 = src.MV_CABLES[mm]["i0"]
        say(f"thermal {mm}", r=r90(mm), w=3 * i0 ** 2 * r90(mm) / 1000,
            t_all=70 / (3 * i0 ** 2 * r90(mm) / 1000), t4=t_soil(1, .8, mm), ti=t_int(mm))
    ref = t_soil(1, .8)
    rows = {"depth": (70, t_soil(1, 1)), "soil": (70, t_soil(1.5, .8)), "ground": (60, ref),
            "pair": (70, ref + t_mut(1, .8, .4))}
    for (name, (dt, t)), f in zip(rows.items(), FAC):
        say(f"factor {name}", t=t, amps=amps(630, dt, t), circuit=amps(630, dt, t) / 660, table=f)
    for mm in (240, 400, 630):
        t = t_soil(1.5, 1, mm) + t_mut(1.5, 1, .4)
        i = amps(mm, 60, t)
        say(f"in place {mm}", circuit=i, ratio=i / src.MV_CABLES[mm]["i0"], out=t,
            table=src.MV_CABLES[mm]["i0"] * FTOT)
    say("steps 630", **{f"s{k}": 660 * float(np.prod(FAC[:k])) for k in range(5)}, f=FTOT)
    for u, mm in ((4, 630), (3, 400), (3, 240), (2, 240), (1, 240)):
        iz = src.MV_CABLES[mm]["i0"] * FTOT
        for nm, i in (("95", amp(5 * u)), ("poc", amp(5 * u, pf=l18.PF_UNIT)),
                      ("rated", 1000 * 5.5 * u / (S3 * 33)), ("low", 1000 * 5.5 * u / (S3 * 33 * .9))):
            say(f"{u} units on {mm} {nm}", a=i, iz=iz, pct=100 * i / iz, temp=30 + 60 * (i / iz) ** 2)


def soil() -> None:
    probes = (1.0, 1.1, .9, 1.2, .95, 1.05, 1.3, 1.0, .85, 1.1,
              1.45, .98, 1.02, 1.75, .92, 1.15, 1.07, .99, 1.60, 1.25)
    p = np.array(probes)
    q = float(np.quantile(p, .9))
    say("probes", n=len(p), mean=p.mean(), median=np.median(p), p90=q, top=p.max(),
        above15=int((p > 1.5).sum()))
    for name, rho in (("mean", p.mean()), ("p90", q), ("basis", 1.5), ("top", p.max()), ("dry", 2.5)):
        say(f"630 with soil {name}", rho=rho,
            a=amps(630, 60, t_soil(rho, 1) + t_mut(rho, 1, .4)))
    # n equal cables in a row: the middle one
    for gap in (.4, .2):
        for n in (1, 2, 3, 4, 6):
            m = (n - 1) // 2
            near = sum(t_mut(1.5, 1, gap * abs(k - m)) for k in range(n) if k != m)
            say(f"row of {n} at {gap}", a=amps(630, 60, t_soil(1.5, 1) + near))
    # crossing under the public track: duct at 1.5 m, air in the duct 0.35 K m/W
    for mm in (240, 400):
        base = t_soil(1.5, 1.5, mm) + .35
        for s in (None, .4, 1.0):
            t = base + (t_mut(1.5, 1.5, s) if s else 0)
            say(f"crossing {mm} s={s}", a=amps(mm, 60, t))
        say(f"crossing {mm} filled s=0.4", a=amps(mm, 60, base - .25 + t_mut(1.5, 1.5, .4)))
    say("trench 400 alone", a=amps(400, 60, t_soil(1.5, 1, 400)))
    # temperature along string 1 at full power: route km, extra resistance
    i4 = amp(20)
    rows = []
    for x in np.arange(0, 1.881, .01):
        extra, rho = 0.0, 1.5
        if 0.62 <= x <= .68:
            extra = .35
        if 1.30 <= x <= 1.50:
            rho = 2.5
        t = t_int(630) + t_soil(rho, 1) + t_mut(rho, 1, .4) + extra
        rows.append((float(x), 30 + 3 * i4 ** 2 * r90(630) / 1000 * t))
    table("ch24-r-dts.csv", "km,t", rows)
    v = np.array([r[1] for r in rows])
    say("fibre", usual=v[0], duct=v[65], dry=v[140])


DELTA = 0.5e-6                    # m2/s, soil (teaching)
TAU = 1.5                         # h, the cable itself
def soil_step(t_h, rho: float, depth: float, d: float):
    """Rise of the cable's surface per W/m, t hours after a step (K m/W)."""
    t = np.maximum(np.asarray(t_h, float), 1e-6) * 3600
    return rho / (4 * math.pi) * (exp1(d ** 2 / (16 * DELTA * t)) - exp1(depth ** 2 / (DELTA * t)))


def slow() -> None:
    d = .121
    full = t_soil(1.5, 1)
    for h in (1, 6, 24, 24 * 7, 24 * 30, 24 * 365):
        say(f"soil after {h} h", k=float(soil_step(h, 1.5, 1, d)),
            pct=100 * float(soil_step(h, 1.5, 1, d)) / full)
    for h in (1, 3, 6):
        say(f"cable after {h} h", pct=100 * (1 - math.exp(-h / TAU)))
    table("ch24-r-slow.csv", "h,soil,cable", [
        (h, 100 * float(soil_step(h, 1.5, 1, d)) / full, 100 * (1 - math.exp(-h / TAU)))
        for h in np.logspace(-1, 4, 101)])
    ti = t_int(630)
    tot = ti + full
    wz = 60 / tot                                    # W/m at the rating, one cable alone
    # daily half sine current, 12 h of sun: loss factor 0.25
    dt = .1
    lag = np.arange(dt / 2, 40 * 24, dt)
    edge = np.arange(0, 40 * 24 + dt / 2, dt)
    g_s = np.diff(np.r_[0, soil_step(edge[1:], 1.5, 1, d)])
    g_i = ti * np.diff(1 - np.exp(-edge / TAU))
    hour = np.arange(0, 24, dt)
    shape = np.where((hour > 6) & (hour < 18), np.sin(np.pi * (hour - 6) / 12), 0) ** 2
    mean = shape.mean()
    n = len(hour)
    kern = np.zeros(n)
    for k in range(n):
        kern[k] = (g_s[k::n] + g_i[k::n]).sum()
    osc = np.array([sum((shape[(m - k) % n] - mean) * kern[k] for k in range(n)) for m in range(n)])
    peak = float((mean * tot + osc).max())
    say("cyclic", loss_factor=mean, factor=math.sqrt(tot / peak), peak_hour=hour[int(np.argmax(osc))],
        simple=math.sqrt(tot / (ti + mean * full)), only_mean=1 / math.sqrt(mean))
    # overload from a steady 85 % of the rating
    th0 = 30 + 60 * .85 ** 2
    say("overload start", t=th0)
    for k in (1.1, 1.2, 1.3, 1.5):
        dw = (k ** 2 - .85 ** 2) * wz
        h = np.arange(.01, 400, .01)
        th = th0 + dw * (ti * (1 - np.exp(-h / TAU)) + soil_step(h, 1.5, 1, d))
        first = h[np.argmax(th >= 90)] if (th >= 90).any() else math.inf
        say(f"overload {k}", hours=first, final=30 + 60 * k ** 2, after1=th[99])
    for k in (1.0, 1.2, 1.3, 1.5):
        dw = (k ** 2 - .85 ** 2) * wz
        h = np.arange(0, 12.01, .1)
        table(f"ch24-r-over{int(k * 100)}.csv", "h,t", [
            (x, th0 + dw * (ti * (1 - math.exp(-x / TAU)) + (float(soil_step(x, 1.5, 1, d)) if x else 0)))
            for x in h])
    for t in (70, 80, 90, 98, 106):
        say(f"life at {t}", ratio=2 ** ((90 - t) / 8), years=40 * 2 ** ((90 - t) / 8))


BASE = {1: 630, 2: 400, 3: 240, 4: 240}


def drop() -> None:
    totals = []
    for name, pf in (("pf 0.95", .95), ("pf 1", 1.0)):
        tot = 0.0
        for k, km in enumerate(WS[1]):
            mm = BASE[k + 1]
            d = src.MV_CABLES[mm]
            du = cb.drop_pct(amp(20 - 5 * k, pf=pf), km, r90(mm), d["x"], pf, 33)
            tot += du
            say(f"rise section {k + 1} {name}", pct=du, sum=tot, i=amp(20 - 5 * k, pf=pf),
                kw=cb.loss_kw(amp(20 - 5 * k, pf=pf), r90(mm), km))
        totals.append(tot)
    say("one section by hand", r=r90(630), i=amp(20), kw=cb.loss_kw(amp(20), r90(630), 1.88),
        volts=S3 * amp(20) * 1.88 * (r90(630) * .95 + .101 * .3122))
    for mm in (240, 630):
        dd = src.MV_CABLES[mm]
        say(f"last section {mm}", pct=cb.drop_pct(amp(20), 1.88, r90(mm), dd["x"], .95, 33),
            kw=cb.loss_kw(amp(20), r90(mm), 1.88))
    p = l18.year()["w_av"]
    say("wind year", gwh=p.sum() / 1000, cf=p.mean() / 60, loss_load=(p ** 2).mean() / 3600,
        square_cf=(p.mean() / 60) ** 2, ratio=(p ** 2).mean() / p.mean() ** 2)
    i = amp(1.0) * p / 3
    say("last section of a year", mwh630=cb.annual_loss_mwh(i, r90(630), 1.88),
        full=cb.loss_kw(amp(20), r90(630), 1.88) * 8.76,
        by_mean=float(3 * i.mean() ** 2 * r90(630) * 1.88 * 8760 / 1e6))
    along = 21.34 / sum(map(sum, WS.values()))
    say("beside the roads", ratio=along, pct=totals[0] * along)


def fault() -> None:
    for ik, t in ((12.5, 1.0), (12.5, .5), (6.0, 1.0)):
        say(f"section for {ik} kA {t} s", mm2=cb.adiabatic_mm2(ik, t, 94))
    for mm in (240, 400, 630):
        say(f"withstand {mm}", ka=cb.withstand_ka(mm, 1.0, 94))
    # derive k: c 2.5e6 J/m3K, rho 2.82e-8 at 20 C, 90 -> 250 C
    b = 1 / AL - 20
    say("k by hand", al=math.sqrt(2.5e6 * (b + 20) / 2.82e-8 * math.log((250 + b) / (90 + b))) / 1e6,
        temp_12=(b + 90) * math.exp((12.5e3 ** 2 * 1.0) / (240 ** 2) * 1e12 / (2.5e6 * (b + 20) / 2.82e-8)) - b)
    say("two phase", closed=S3 / 2 * BOTH_KA, open_=S3 / 2 * (6.40 + 1.36))
    for ik, t in ((S3 / 2 * 7.76, .3), (S3 / 2 * 7.76, .5), (S3 / 2 * 12.5, .3), (S3 / 2 * 12.5, 1.0)):
        say(f"screen for {ik:.1f} kA {t} s", mm2=cb.adiabatic_mm2(ik, t, 143))
    say("35 mm2 screen, coupler closed", s=(35 * 143 / (S3 / 2 * 12.5e3)) ** 2)
    for t in (.3, .5, 1.0):
        say(f"35 mm2 screen {t} s", ka=cb.withstand_ka(35, t, 143))
    say("resistor fault", mm2=cb.adiabatic_mm2(.4, 10, 143))


def pv_string() -> None:
    imp, vmp, n = 13.11, 26 * 41.96, 4200
    h = l18.year()["pv_av"]
    lf = float(((h / h.max()) ** 2).sum())
    say("PV string", v=vmp, isc=13.98, fuse=1.5 * 13.98, hours=lf)
    base = None
    for mm, cost in ((4, 0.0), (6, 30.0), (10, 84.0)):
        r = 0.0222 / mm * 120
        loss = imp ** 2 * r
        mwh = loss * lf * n / 1e6
        yearly = cost * n / 1000 * YEARLY
        say(f"string cable {mm}", r=r, dv=imp * r, pct=100 * imp * r / vmp, w=loss, mwh=mwh,
            value=mwh * PRICE / 1000, extra=cost * n / 1000, yearly=yearly,
            both=mwh * PRICE / 1000 + yearly)
    for name, d, a, w in (("pv", .0065, .7, 13.11 ** 2 * .0222 / 6),
                          ("riser", .092, .6, 3 * 276 ** 2 * .1603e-3)):
        say(f"sun {name}", sun=a * d * 1000, own=w, share=100 * a * d * 1000 / (a * d * 1000 + w))


# -------------------------------------------------------- B product, field
def product() -> None:
    u0 = 33 / S3
    a, b = 12.7, 20.7
    say("field", mean=u0 / 8, inner=u0 / (a * math.log(b / a)), outer=u0 / (b * math.log(b / a)))
    for t in (8.0, 6.9):
        say(f"field thickness {t}", inner=u0 / (a * math.log((a + t) / a)))
    say("strands", n=1 + sum(6 * k for k in range(1, 5)), area=61 * math.pi / 4 * 3.6 ** 2)
    for name, hi, lo in (("drum 1", 8.38, 7.98), ("drum 2", 8.88, 7.58), ("drum 3", 8.22, 8.02)):
        say(f"eccentric {name}", mean=(hi + lo) / 2, ecc=100 * (hi - lo) / hi, minimum=100 * lo / 8)
    say("capability", cpk=min(8.8 - 8.15, 8.15 - 7.6) / (3 * .16), k133=min(8.8 - 8.2, 8.2 - 7.6) / (3 * 1.33))
    say("dielectric", w33=3 * W * .30e-9 * 19053 ** 2 * .004, w132=3 * W * .20e-9 * 76210 ** 2 * .001,
        joule=3 * 445.5 ** 2 * r90(630) / 1000)


def pull(parts, w=74.0, mu=.35) -> list:
    t, out = 0.0, []
    for kind, v in parts:
        t = t + w * mu * v if kind == "m" else t * math.exp(mu * math.radians(v))
        out.append(t / 1000)
    return out


def field() -> None:
    a = [("m", 200), ("b", 90), ("m", 150), ("b", 45)]
    f, r = pull(a), pull(a[::-1])
    say("pull forward", t=" ".join(f"{x:.2f}" for x in f))
    say("pull reverse", t=" ".join(f"{x:.2f}" for x in r))
    say("bend", e90=math.exp(.35 * math.pi / 2), e45=math.exp(.35 * math.pi / 4))
    say("limits", kn=30 * 3 * 400 / 1000, side=max(f[1], f[3]) / 1.6, side_r=max(r[0], r[2]) / 1.6,
        radius=15 * .106, rad630=15 * .121, rad240=15 * .092)


def pv_sections() -> list:
    """(units, km) of every PV section, plan of chapter 18."""
    from companion.ch14 import sources as s14
    sub = np.asarray(s14.SITE_SUB, float) / 1000
    b = [np.array([7.235, 3.065 - .17 * k]) for k in range(5)]
    b += [np.array([7.965, 3.065 - .17 * k]) for k in range(5)]
    out = []
    for f in ([1, 2, 3, 4], [0, 5, 6], [7, 8, 9]):
        pos = sub
        for k, n in enumerate(f):
            out.append((len(f) - k, float(np.hypot(*(b[n] - pos))), (pos[0] < 7.6) != (b[n][0] < 7.6)))
            pos = b[n]
    return out


def cuts() -> dict:
    out = {630: [], 400: [], 240: []}
    for s in WS.values():
        for k, km in enumerate(s):
            out[BASE[k + 1]].append(km)
    for n, km, _ in pv_sections():
        out[{4: 630, 3: 400}.get(n, 240)].append(round(km, 2))
    return out


KG = {630: 9.2, 400: 7.2, 240: 5.4}


def ffd(lengths, drum: float) -> list:
    """Full drums first; then the pieces, longest first, each into the first
    drum with room."""
    pieces, joints = [], 0
    for x in lengths:
        n = math.ceil(x / drum - 1e-9)
        joints += n - 1
        pieces += [drum] * (n - 1) + [x - (n - 1) * drum]
    left = []
    for x in sorted(pieces, reverse=True):
        for k, r in enumerate(left):
            if r >= x - 1e-9:
                left[k] = r - x
                break
        else:
            left.append(drum - x)
    return [len(left), joints, sum(left), 100 * sum(left) / (len(left) * drum)]


def drums() -> None:
    c = cuts()
    for n, km, x in pv_sections():
        say("PV section", units=n, km=km, crosses=x)
    for mm, ls in c.items():
        ls = [1.02 * x for x in ls]
        say(f"lengths {mm}", n=len(ls), km=sum(ls), route=sum(ls) / 1.02, max=max(ls),
            cost=sum(ls) / 1.02 * src.MV_CABLES[mm]["cost"])
        say(f"pieces {mm}", km=" ".join(f"{x:.3f}" for x in sorted(ls, reverse=True)))
        for drum in (.5, 1.0, 1.2, 1.4, 1.5, 2.1):
            q = ffd(ls, drum)
            say(f"drum {mm} {drum} km", drums=q[0], joints=q[1], left=q[2], pct=q[3],
                gross=drum * KG[mm] + 2)
    km = sum(sum(v) for v in c.values())
    say("route", km=km, wind=sum(map(sum, WS.values())), pv=sum(x[1] for x in pv_sections()))
    for j in (0, 10, 25):
        say(f"faults with {j} joints", cable=.01 * km * 25, joints=.002 * j * 25)
    say("markers", posts=math.ceil(km * 1000 / 50) + 60 + 2 * 12, tape=1.05 * km)
    v = .55 * 299.79
    say("echo", v=v, m=v * 26.7 / 2, late=.05 * v * 26.7 / 2)
    depth = np.array([1.02, 1.05, .98, 1.00, 1.04, .95, .97, .79, 1.01, .99,
                      .96, 1.03, 1.00, .98, .76, .94, .97, 1.02, .93])
    say("depth", mean=depth.mean(), low=depth.min(), below=int((depth < .8).sum()), n=len(depth))
    for h in (68, 120):
        say(f"repair {h} h", mwh=h * 4 * l18.year()["w_av"].mean() / 12)


# ---------------------------------------------------------- C switchgear
def gear() -> None:
    for name, ik, xr, ip in (("33", 12.5, 14, 63), ("132", 7.2, 15, 80), ("0.4", 9.45, 4, 30)):
        p = cb.peak_ka(ik, xr)
        say(f"duty {name}", ik=ik, kappa=p / ik / math.sqrt(2), ip=p, of=100 * p / ip)
    say("132 highest", poc=1500 / (S3 * 132), conv=1.2 * 110 / (S3 * 132))
    tau = 14 / W * 1000
    for t in (10, 40, 60):
        say(f"dc part {t} ms", tau=tau, pct=100 * math.exp(-t / tau))
    for xr in (10, 30, 45):
        ta = xr / W * 1000
        say(f"dc part X/R {xr}", tau=ta, p40=100 * math.exp(-40 / ta))
    t = np.arange(0, 100.1, .5)
    ph = math.atan(14)
    iac = math.sqrt(2) * 12.5 * np.sin(W * t / 1000 - math.pi / 2)
    idc = math.sqrt(2) * 12.5 * np.exp(-t / tau)
    table("ch24-r-dc.csv", "t,i,dc", zip(t, iac + idc, idc))
    say("dc curve", peak=float((iac + idc).max()), phi=math.degrees(ph))
    for a in (.15, .25):
        say(f"bar force {a} m", kn=2e-7 * 63e3 ** 2 / a / 1000, today=2e-7 * 32e3 ** 2 / a / 1000)
    say("cleats", kn=.17 * 63 ** 2 / .14 / 1000)
    for name, i, a, s in (("100x10", 2500, 1000, .22), ("2x100x10", 2500, 2000, .44), ("120x10", 1600, 1200, .26)):
        p = i ** 2 * .0222 / a * 1.067
        say(f"bar {name}", w=p, rise=p / (9 * s))
    say("arc", mj1=3 * 500 * 12.5e3 / 1e6, mj01=3 * 500 * 12.5e3 * .1 / 1e6, mj25=37.5,
        tnt=3 * 500 * 12.5e3 / 4.6e6)
    b = 30 * 25 ** 2
    u = 2000 * .4 ** 2 + 10 * 6 ** 2 + 3 * 12 ** 2
    say("wear", budget=b, load=2000 * .4 ** 2, feeder=360, close=432, used=100 * u / b)
    say("spring", one=120 + 300 + 120, two=2 * (120 + 300) + 120)
    for lk in (.1, .5, 1.0):
        say(f"SF6 {lk} %", kg=54, year=54 * lk / 100 * 24, life=54 * lk / 100 * 24 * 30)
    for t in (-25, 20, 55):
        say(f"SF6 pressure {t} C", bar=1.4 * (t + 273) / 293)
    for ic, z in ((1, 5000), (3, 10000), (3, 20000), (5, 20000)):
        say(f"chop {ic} A {z}", kv=ic * z / 1000, ratio=ic * z / 1000 / (33 * math.sqrt(2) / S3))
    c = {f: sum(src.MV_CABLES[BASE[k + 1]]["c"] * km for k, km in enumerate(s)) for f, s in WS.items()}
    say("charging WS1", c=c[1], a=33e3 / S3 * W * c[1] * 1e-6)
    ctot = sum(c.values()) + sum(src.MV_CABLES[{4: 630, 3: 400}.get(n, 240)]["c"] * km
                                 for n, km, _ in pv_sections())
    say("charging all", c=ctot, a=33e3 / S3 * W * ctot * 1e-6, mvar=33 ** 2 * W * ctot * 1e-6)
    for v in (250, 300, 400):
        say(f"dc gaps {v} V", n=math.ceil(1500 / v), with_margin=math.ceil(1.25 * 1500 / v))
    for tq in (70, 50, 35, 20):
        f = tq / (.2 * .012)
        say(f"torque {tq}", kn=f / 1000, r=math.sqrt(70 / tq), heat=5 * math.sqrt(70 / tq))
    say("contact", loss=1600 ** 2 * 41e-6, bad=1600 ** 2 * 52e-6)
    say("heater", w=18 * 3.5 * 5)


def interlock() -> list:
    ok = []
    for brk in (0, 1):
        for truck in (0, 1):
            for earth in (0, 1):
                for door in (0, 1):
                    if earth and truck or door and not earth or brk and earth or brk and not truck:
                        continue
                    ok.append((brk, truck, earth, door))
    return ok


# ------------------------------------------------------------ D and E
def board() -> None:
    say("incomer", rated=1000 * 63 / (S3 * 33), over=1.1 * 1000 * 63 / (S3 * 33),
        low=1000 * 63 / (S3 * 33 * .95))
    say("earth bar", mm2=cb.adiabatic_mm2(25, 1, 143), three=cb.adiabatic_mm2(25, 3, 143))
    say("interlock", n=len(interlock()))
    say("terminals", n=76 + 200 + 48 + 44 + 50 + 40, spare=1.2 * 458)


LV = (("trip", 5, 120), ("drain", 14, 200), ("dc", 19, 15), ("light", 23, 150),
      ("staff", 38, 250), ("ups", 48, 20), ("hvac", 51, 80), ("water", 68, 350), ("robots", 91, 400))


def lv() -> None:
    say("LV fault", ka250=5.95, ka400=9.45, s250=cb.adiabatic_mm2(5.95, .1, 143),
        s400=cb.adiabatic_mm2(9.45, .1, 143))
    for name, i, m in LV:
        need = {}
        for mm, (r, iz) in src.LV_CABLES.items():
            dv = 100 * S3 * i * m / 1000 * (cb.r_at(r, 70) * .85 + .08 * .527) / 400
            if iz * .8 >= i and "heat" not in need:
                need["heat"] = mm
            if dv <= 3 and "drop" not in need:
                need["drop"] = mm
        mm = max(need["heat"], need["drop"], 25)
        r = src.LV_CABLES[mm][0]
        dv = 100 * S3 * i * m / 1000 * (cb.r_at(r, 70) * .85 + .08 * .527) / 400
        zs = .024 + 2 * m / 1000 * cb.r_at(r, 70)
        say(f"LV {name}", i=i, m=m, heat=need["heat"], drop=need["drop"], mm2=mm, pct=dv, zs=zs, fault=230 / zs)
    for n, f in ((1, 1), (3, .82), (6, .73), (12, .68)):
        say(f"tray {n}", a=158 * f)
    # 100 A breakers, type C 10 In and D 20 In, on the water feeder
    zs = .024 + .7 * cb.r_at(src.LV_CABLES[95][0], 70)
    say("water loop", zs=zs, i=230 / zs, c=1000, d=2000, z_d=230 / 2000)
    i_st = 6 * 54
    zt = 400 ** 2 / 400e3 * .06
    for mm in (70, 95, 185):
        r, x = .35 * cb.r_at(src.LV_CABLES[mm][0], 70), .35 * .08
        cos = .35
        sin = math.sqrt(1 - cos ** 2)
        d_t = S3 * i_st * zt * sin / 400
        d_c = S3 * i_st * (r * cos + x * sin) / 400
        say(f"motor start {mm}", i=i_st, board=100 * d_t, motor=100 * (d_t + d_c),
            torque=100 * (1 - d_t - d_c) ** 2)
    for mm, m in ((2.5, 80), (2.5, 200), (4, 200)):
        dv = 5 * 2 * m * .02197 / mm
        say(f"trip coil {mm} {m}", dv=dv, v=96.2 - dv, pct=100 * (96.2 - dv) / 110)
    for mm in (35, 50, 70):
        say(f"battery cable {mm}", pct=100 * 150 * 20 * .0220 / mm / 110)
    say("battery fault", mm2=cb.adiabatic_mm2(3.1, .02, 143))
    say("ups", i=33e3 / (S3 * 400), limit=2 * 33e3 / (S3 * 400))
    i_g = 125e3 / (S3 * 400)
    say("generator", rated=i_g, first=i_g / .12, mid=i_g / .2, steady=i_g / 2, boost=3 * i_g)
    for h in (.2, .33, .5):
        say(f"neutral {h}", ratio=3 * h / math.sqrt(1 + h ** 2))
    say("inverter link", i=5.5e6 / (S3 * 600), per=538 * .7, n=math.ceil(5.5e6 / (S3 * 600) / (538 * .7)),
        n_uneven=math.ceil(1.25 * 5.5e6 / (S3 * 600) / (538 * .7)))
    for dt in (5, 10):
        say(f"room {dt} K", m3h=6650 * 3600 / (1.2 * 1005 * dt))
    say("room hill", m3h=6650 * 3600 / (1.05 * 1005 * 10))


# --------------------------------------------------------- F collector, export
def graded() -> None:
    p = l18.year()["w_av"] / 12
    ohm = {k: v[1] for k, v in l18.CABLE.items()}
    for name, mm in {"240": (240,) * 4, "630 240": (630, 240, 240, 240), "630 400": (630, 400, 240, 240),
                     "630 630": (630, 630, 240, 240), "630": (630,) * 4}.items():
        loss = sum(l18.string_loss(s, p, 33., [ohm[m] for m in mm]) for s in WS.values())
        cost = sum(src.MV_CABLES[m]["cost"] * x for s in WS.values() for m, x in zip(mm, s))
        say(f"string plan {name}", mwh=loss, value=loss * PRICE / 1000, cost=cost, yearly=cost * YEARLY,
            both=loss * PRICE / 1000 + cost * YEARLY)
    say("630/400/240/240 with r of this chapter", mwh=sum(l18.string_loss(s, p, 33., [r90(m) for m in (630, 400, 240, 240)])
                                                        for s in WS.values()))
    # the same plan with the resistance at the temperature of each hour
    warm = 0.0
    for s in WS.values():
        for k, km in enumerate(s):
            mm = BASE[k + 1]
            i = amp(1.0) * p * (4 - k)
            t = 30 + 60 * (i / (src.MV_CABLES[mm]["i0"] * FTOT)) ** 2
            warm += float((3 * i ** 2 * src.MV_CABLES[mm]["r20"] * SKIN[mm] * (1 + AL * (t - 20)) * km).sum() / 1e6)
    say("string plan at real temperature", mwh=warm)


def budget() -> dict:
    """Yearly losses from the unit terminals to the connection point, MWh."""
    y = l18.year()
    w, pv = y["w_av"], y["pv_av"]
    poc = np.clip(y["net"], 0, None)
    f = {4: .064, 3: .0997, 2: .160, 1: .160}
    pf = 1.0
    cab = sum(float((3 * (amp(1, pf=pf) * w / 12 * (4 - k)) ** 2 * f[4 - k] * km).sum() / 1e6)
              for s in WS.values() for k, km in enumerate(s))
    cab_pv = sum(float((3 * (amp(1, pf=pf) * pv / 10 * n) ** 2 * f[n] * km).sum() / 1e6)
                 for n, km, _ in pv_sections())
    unit_w = 12 * float((.050 * (w / 12 / 5.6) ** 2).sum())
    unit_pv = 10 * float((.045 * (pv / 10 / 5.5) ** 2).sum())
    unit = unit_w + unit_pv
    a, b = w * 2 / 3 + pv * .3, w / 3 + pv * .7
    main = float((.250 * (a / 63) ** 2 + .250 * (b / 63) ** 2).sum())
    line = float((.847 * (poc / 132) ** 2).sum())
    idle_main, idle_unit = 2 * .035 * 8760, (12 * .007 + 10 * .0045) * 8760
    d = dict(cables=cab + cab_pv, unit=unit, main=main, line=line, idle_main=idle_main, idle_unit=idle_unit)
    say("loss budget", **d, load=cab + cab_pv + unit + main + line, idle=idle_main + idle_unit, all=sum(d.values()))
    model = float(y["el_loss"].sum())
    mv = cab + cab_pv + main + line + idle_main
    wind, sun = unit_w + 12 * .007 * 8760, unit_pv + 10 * .0045 * 8760
    say("by boundary", cables=cab + cab_pv, main=main + idle_main, line=line, from_33kv=mv, wind_units=wind,
        pv_units=sun, wind_load=unit_w, pv_load=unit_pv, all=mv + wind + sun)
    say("shortfall of the model", curve_at_33kv=mv + sun - model, curve_at_unit=mv + sun + wind - model,
        need_if_33kv=mv + sun)
    say("model", all=float(y["el_loss"].sum()), idle=.10 * 8760, load=float(y["el_loss"].sum()) - 876,
        poc=float(poc.sum()))
    return d


def sheath() -> None:
    for i, L in ((460, 300), (460, 800), (7_200, 800), (20_000, 800)):
        say(f"sheath {i} A {L} m", v=cb.sheath_v(i, 140, 105, L))
    e = cb.sheath_v(460, 140, 105, 1)
    say("sheath per m", mv=1000 * e, m=2e-7 * math.log(280 / 105))
    # both ends: E against sheath resistance 0.13 ohm/km and its own reactance
    x = W * 2e-7 * math.log(280 / 105)
    ic = e / math.hypot(.13e-3, x)
    say("both ends", x_uohm_m=1e6 * x, z_uohm_m=1e6 * math.hypot(.13e-3, x), i=ic, kw=3 * ic ** 2 * .13e-3 * 800 / 1000, core=3 * 460 ** 2 * 2.6e-5 * 800 / 1000)
    say("charging 132", cable=cb.charging_a(132, .2, 7.06), mvar=132 ** 2 * W * .2e-6 * 7.06,
        line=132 ** 2 * W * .009e-6 * 7.06)


A_C, E_C, ALPHA_C = 350e-6, 77e9, 19e-6         # conductor of the line (teaching)


def sag(t: float, elastic: bool = True, span: float = 300.0, h0: float = 19e3, w: float = 11.0) -> tuple:
    """Tension (N) and sag (m) at conductor temperature t, everyday 15 C."""
    s0 = cb.sag_m(w, span, h0)
    l0 = span + 8 * s0 ** 2 / (3 * span)
    grow = l0 * ALPHA_C * (t - 15)
    lo, hi = 1e3, 1e5
    for _ in range(80):
        h = (lo + hi) / 2
        f = cb.sag_m(w, span, h)
        have = span + 8 * f ** 2 / (3 * span)
        want = l0 + grow + ((h - h0) * span / (E_C * A_C) if elastic else 0)
        lo, hi = (h, hi) if have > want else (lo, h)
    return h, cb.sag_m(w, span, h)


def tower() -> None:
    for span in (250, 300, 350):
        say(f"sag span {span}", m=cb.sag_m(11, span, 19e3))
    for t in (15, 50, 75):
        for e in (False, True):
            h, f = sag(t, e)
            say(f"sag at {t} C elastic={e}", kn=h / 1000, m=f)
    l0 = 300 + 8 * cb.sag_m(11, 300, 19e3) ** 2 / 900
    say("length", l0=l0, extra=l0 * 19e-6 * 60)
    say("tower", cold=7 + cb.sag_m(11, 300, 19e3) + 2, hot=7 + sag(75, False)[1] + 2)
    for v in (30, 40):
        q = .5 * 1.225 * v ** 2 * .0245
        say(f"wind {v}", n=q, sum=math.hypot(q, 11), deg=math.degrees(math.atan(q / 11)))
    table("ch24-r-sag.csv", "x,cold,hot", [
        (x, 18 - 4 * cb.sag_m(11, 300, 19e3) * (x / 300) * (1 - x / 300),
         18 - 4 * sag(75, False)[1] * (x / 300) * (1 - x / 300)) for x in np.arange(0, 301, 10.)])
    for k in (16, 20, 25, 31):
        say(f"creepage {k}", mm=145 * k, discs=math.ceil(145 * k / 290))
    for r in (5, 10, 20):
        say(f"footing {r}", kv=30 * r + 450)
    for d, m in ((1.0, .85), (.85, .85), (.85, .5)):
        e = 145 / S3 * math.sqrt(2) / (1.225 * math.log(400 / 1.225))
        e0 = 30 * m * d * (1 + .3 / math.sqrt(d * 1.225))
        say(f"corona air {d} surface {m}", e=e, onset=e0, margin=e0 / e)


D_C = 0.0245


def line_amps(t_air, v, p_hpa=875.0, sun=1000.0, t_c=75.0, absorb=.5, emit=.5, angle=90.0):
    """Rating of the 132 kV conductor, wind v (m/s) at an angle to the wire.
    Convection: the larger of still-air and forced cooling (thin wires)."""
    t_air, v = np.asarray(t_air, float), np.asarray(v, float)
    tf = (t_air + t_c) / 2
    rho = p_hpa * 100 / (287.05 * (tf + 273.15))
    mu = 1.458e-6 * (tf + 273.15) ** 1.5 / (tf + 383.4)
    k = 0.02424 + 7.477e-5 * tf - 4.407e-9 * tf ** 2
    re = D_C * rho * np.maximum(v, 0) / mu
    q_f = np.maximum(1.01 + 1.35 * re ** .52, .754 * re ** .6) * k * (t_c - t_air)
    f = math.radians(angle)
    q_f = q_f * (1.194 - math.cos(f) + .194 * math.cos(2 * f) + .368 * math.sin(2 * f))
    q_n = 3.645 * rho ** .5 * D_C ** .75 * (t_c - t_air) ** 1.25
    q_c = np.where(v > 0, np.maximum(q_f, q_n), q_n)
    q_r = math.pi * D_C * emit * 5.67e-8 * ((t_c + 273.15) ** 4 - (t_air + 273.15) ** 4)
    r = .10e-3 * (1 + AL * (t_c - 20))
    return np.sqrt(np.maximum(q_c + q_r - absorb * D_C * np.asarray(sun), 0) / r)


def weather() -> None:
    for t, v in ((25, .6), (35, .6), (45, .6), (35, 0), (45, 0), (45, .3), (35, 2), (45, 2)):
        say(f"line {t} C {v} m/s", a=float(line_amps(t, v)))
    v = np.arange(0, 3, .01)
    for t in (35, 45):
        a = line_amps(t, v)
        say(f"wind needed {t} C", for437=v[np.argmax(a >= 437.4)], for460=v[np.argmax(a >= 460.4)])
    for name, kw in (("across", {}), ("45 deg", dict(angle=45)), ("along", dict(angle=0)),
                     ("dark .9/.7", dict(absorb=.9, emit=.7)), ("dark .9/.5", dict(absorb=.9, emit=.5))):
        a = line_amps(45, np.arange(0, 4, .01), **kw)
        say(f"wire {name}", still=a[0], at06=a[60], for437=.01 * np.argmax(a >= 437.4),
            for460=.01 * np.argmax(a >= 460.4))
    table("ch24-r-line.csv", "v,t25,t35,t45", [(x, *(float(line_amps(t, x)) for t in (25, 35, 45)))
                                               for x in np.arange(0, 3.01, .05)])
    # heat balance by hand, 45 C, 0.6 m/s
    r = .10e-3 * (1 + AL * 55)
    q_r = math.pi * D_C * .5 * 5.67e-8 * (348.15 ** 4 - 318.15 ** 4)
    i = float(line_amps(45, .6))
    say("balance 45 C 0.6", r=r * 1000, sun=.5 * D_C * 1000, rad=q_r, conv=i ** 2 * r - q_r + .5 * D_C * 1000,
        joule437=437.4 ** 2 * r, joule460=460.4 ** 2 * r)
    r06 = i ** 2 * r
    i = float(line_amps(45, .4))
    say("balance 45 C 0.4", a=i, conv=i ** 2 * r - q_r + .5 * D_C * 1000, by_root=35.222 * math.sqrt(.4 / .6))
    j = 3e-3 * r90(400) / 3 * 351 ** 2
    say("heat way", wire=r06, wire_k=30 / r06, core=j, core_k=60 / j, ratio=60 / j / (30 / r06))
    h, *_ = s15.hourly_inputs()
    t, p = h["t_air_c"].to_numpy(float), h["p_hpa"].to_numpy(float)
    v60, v100 = h["ws_60m_ms"].to_numpy(float), h["ws_100m_ms"].to_numpy(float)
    a = np.clip(np.log(np.maximum(v100, .1) / np.maximum(v60, .1)) / math.log(100 / 60), 0, .5)
    v10 = v60 * (10 / 60) ** a
    ghi = h["ghi_wm2"].to_numpy(float)
    y = l18.year()
    need = 1000 * np.clip(y["net"], 0, None) / (S3 * 132 * .95)
    have = line_amps(t, .5 * v10, p, ghi)             # half the 10 m wind reaches the wire across
    use = need / have
    for name, vv, kw in (("half across", .5 * v10, {}), ("half along", .5 * v10, dict(angle=0)),
                         ("half along dark .9/.7", .5 * v10, dict(angle=0, absorb=.9, emit=.7)),
                         ("no wind", 0 * v10, {})):
        a_ = line_amps(t, vv, p, ghi, **kw)
        say(f"year, {name}", lowest=a_.min(), worst=100 * (need / a_).max(), over=int((need > a_).sum()))
    k = int(np.argmax(use))
    say("line in the data year", hottest=t.max(), lowest=have.min(), at_t=t[np.argmin(have)],
        v_half=.5 * v10[np.argmin(have)], need_then=need[np.argmin(have)], worst=100 * use.max(),
        worst_t=t[k], worst_need=need[k], worst_have=have[k])
    full = need > .95 * 460.4
    say("full export hours", n=int(full.sum()), least_v10=v10[full].min(), median_v10=np.median(v10[full]),
        lowest=have[full].min(), hottest=t[full].max())
    say("pv alone", a=amp(50, 132))
    b = np.linspace(0, 12, 13)
    table("ch24-r-lineyear.csv", "v,need,have", [(v10[j], need[j], have[j]) for j in range(0, 8760, 24 + 5)])
    say("below 437", hours=int((have < 437.4).sum()), below460=int((have < 460.4).sum()), bins=len(b))


def ring() -> None:
    for n, mm in zip((8, 7, 6, 5), (630, 400, 240, 240)):
        iz = src.MV_CABLES[mm]["i0"] * FTOT
        say(f"tied with {n}", a=amp(5 * n), iz=iz, share=100 * iz / amp(5 * n), mw=40 * iz / amp(5 * n))


def ring_unequal() -> None:
    """Healthy string of four; four more units arrive at its far end. Each
    section limits everything behind it; near units keep full power."""
    one = amp(5)
    room = [src.MV_CABLES[m]["i0"] * FTOT / one for m in (630, 400, 240, 240)]
    total = min(room[3], 1 + 4)
    for k in (2, 1, 0):
        total = min(room[k], total + 1)
    say("ring, only the far units reduced", units=total, mw=5 * total, extra=5 * total - 20,
        rooms=" ".join(f"{x:.2f}" for x in room))
    p = 20 * l18.year()["w_av"] / 60                  # one string, MW, hour by hour
    say("ring in all winds", mean_kept=float((np.minimum(2 * p, 5 * total) - p).mean()), string=float(p.mean()))


def year_temps() -> None:
    """Conductor temperature hour by hour: cable, soil and one equal neighbour."""
    d, h = .121, np.arange(0, 8761.0)
    y = l18.year()
    cases = {"wind 4 units 630": (630, 4 * y["w_av"] / 12), "wind 3 units 400": (400, 3 * y["w_av"] / 12),
             "wind 3 units 240": (240, 3 * y["w_av"] / 12), "PV 4 units 630": (630, 4 * y["pv_av"] / 10)}
    far2, img2 = .4 ** 2, 4 + .4 ** 2
    sec = np.maximum(h, 1e-6) * 3600
    pair = 1.5 / (4 * math.pi) * (exp1(far2 / (4 * DELTA * sec)) - exp1(img2 / (4 * DELTA * sec)))
    for name, (mm, mw) in cases.items():
        w = 3 * amp(1) ** 2 * mw ** 2 * r90(mm) / 1000
        k = np.diff(t_int(mm) * (1 - np.exp(-h / TAU)) + np.r_[0, soil_step(h[1:], 1.5, 1, d)] + pair)
        # the year follows itself, so start warm
        th = 30 + np.convolve(np.r_[w, w], np.r_[k, np.zeros(8760)])[8760:17520]
        i = amp(1) * mw
        steady = 30 + 3 * i.max() ** 2 * r90(mm) / 1000 * (t_int(mm) + t_soil(1.5, 1) + t_mut(1.5, 1, .4))
        say(f"year temperature {name}", top=th.max(), mean=th.mean(), steady=steady, top_amp=i.max(),
            above80=int((th > 80).sum()))


def main() -> None:
    OUT.clear()
    for f in (resistance, thermal, soil, slow, drop, fault, year_temps, pv_string, product, field, drums, gear,
              board, lv, graded, budget, sheath, tower, weather, ring, ring_unequal):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
