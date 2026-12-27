"""Chapter 25: answers of the step-by-step examples, the project sheet and the
exercises. Teaching values; run: python -m companion.ch25.exercises"""
from math import exp, hypot, log, log10, sqrt
from pathlib import Path
from textwrap import fill

from companion.ch25 import common  # noqa: F401 (puts plantp on the path)
from plantp import transformer as tr

OUT = Path(__file__).parent / "expected" / "exercises.txt"
LINES: list[str] = []
AF = (1 - 1.07 ** -25) / .07            # present value of 1 a year


def say(key: str, **kw) -> None:
    """One line: key and named results, short enough for a page."""
    text = f"{key}: " + ", ".join(f"{k}={v:.6g}" for k, v in kw.items())
    LINES.append(fill(text, 78, subsequent_indent="  "))


def ref_loss(ohmic: float, stray: float, theta: float) -> float:
    """Load loss at 75 C from a test at theta: ohmic x K, stray / K."""
    k = 310 / (235 + theta)
    return ohmic * k + stray / k


def final_rise(t1: float, t2: float) -> float:
    """Final value of an exponential from readings at t and 2t."""
    return t1 ** 2 / (2 * t1 - t2)


def gas(p_gauge: float, t1: float, t2: float) -> float:
    """Gauge pressure (bar) of a sealed gas after a change of temperature."""
    return (1.013 + p_gauge) * (273.15 + t2) / (273.15 + t1) - 1.013


def steps() -> None:
    p, s, z = 36.0, 40.0, .10
    q = p * sqrt(1 / .95 ** 2 - 1)
    i = hypot(p, q) / s
    qt, pt = z * s * i ** 2, .180 * i ** 2 + .028
    sb = hypot(p + pt, q + qt)
    say("int-1 size", q=q, s_poc=i * s, q_tx=qt, s_bus=sb, k40=sb / 40, k50=sb / 50)
    for n in (40, 50):
        hs = tr.hot_spot(sb / n, 40)
        say(f"int-1 heat {n}", hs=hs, rate=tr.ageing_rate(hs))
    zz = 50 / 800 + .10
    say("int-1 fault 50", z=zz, mva=50 / zz, ka=50 / zz / sqrt(3) / 33)
    say("int-1 loss", mwh=28 * 8.76 + 180 * .15 * 8.76,
        money=(28 * 8.76 + 180 * .15 * 8.76) * .07)
    a = 8.76 * .07 * AF
    b = a * .15
    x, y = 1200 + 20 * a + 150 * b, 1050 + 30 * a + 200 * b
    save = 10 * 8.76 + 50 * .15 * 8.76
    say("int-2", a=a, b=b, x=x, y=y, save=save, price=150 / (save * AF) * 1000)
    pk = ref_loss(200, 68, 30)
    w = 1 / 11.3 + 1 / 12
    say("int-3", pk=pk, pen=1.5 * 6.84 + (pk - 290) * .88, p0pct=43.5 / 42 * 100 - 100,
        share=1 / 11.3 / w, total=63 * w * 11.3, rise=final_rise(46, 57),
        gas=gas(.25, 28, 8))


def project() -> None:
    zh = 63 / 2000 + .12
    zc = 126 / 2000 + .12
    say("news", half_mva=63 / zh, half_ka=63 / zh / sqrt(3) / 33,
        closed_ka=126 / zc / sqrt(3) / 33, with_conv=126 / zc / sqrt(3) / 33 + 2.68,
        no_battery=126 / zc / sqrt(3) / 33 + 12.1514 - 9.82271,
        force=(.12 / zh) ** 2, late=897 + 3206, money=(897 + 3206) * .07)


def answers() -> None:
    say("ex wrong clock", du=2.0, i=2 / .24)
    vt = 4.44 * 50 * 1.6 * .12
    vt8 = 600 / sqrt(3) / 8
    say("ex turns", vt=vt, hv=33000 / vt, lv=600 / sqrt(3) / vt, b=vt8 / (4.44 * 50 * .12),
        hv8=33000 / vt8)
    say("ex over", ratio=1.08 / .98, b=1.7 * 1.08 / .98)
    r = 45 / 5500
    x = sqrt(.06 ** 2 - r ** 2)
    say("ex pv circuit", r=r, x=x, best=sqrt(.1), eta=100 * tr.efficiency(.5, 5500, 1, 4.5, 45),
        reg=tr.regulation_pct(r, x, 1, .9))
    z = 5.5 / 344 + .06
    say("ex lv fault", grid=5.5 / 344, z=z, ka=5.5 / (sqrt(3) * .6) / z)
    say("ex q", s=.97 * 5.5, p=95 / 22, q=22 * sqrt((.97 * 5.5) ** 2 - (95 / 22) ** 2))
    say("ex parallel", total=50 * (50 / 10 + 63 / 12) / (50 / 10), other=63 * 10 / 12)
    c = 3 * .0125 / .24
    say("ex circulate", pct=100 * c, amp=1102.2 * c, kw=2 * 290 * c ** 2)
    hs = tr.hot_spot(.9, 40)
    say("ex hot", hs=hs, rate=tr.ageing_rate(hs))
    say("ex day", days=6 / 24 * tr.ageing_rate(104) + 18 / 24 * tr.ageing_rate(74))
    say("ex oil time", h=3 * log(35 / 5))
    ann = (1 - 1.08 ** -20) / .08
    a, b = 8.76 * .05 * ann, 8.76 * .05 * ann * .2
    say("ex bids", ann=ann, a=a, b=b, A=1950 + 28 * a + 215 * b, B=1700 + 42 * a + 290 * b)
    say("ex gap", ux=11.88 * (.12 + .05) / .18, gap=(.18 * 12.5 / 11.88 - .05) * 1000)
    say("ex core", t=4.5 / (.9 * 1.15))
    say("ex force", pu=1 / (.12 + .063), ratio=(.12 / .183) ** 2)
    say("ex refloss", right=ref_loss(200, 60, 24), wrong=260 * 310 / 259)
    say("ex heat", final=final_rise(38, 50.5))
    say("ex gas", p=gas(.30, 25, -10))
    say("ex phase", pct=100 * sqrt(1 / .04 ** 2 - 1) * .0003)
    say("ex penalty", k=2.1 * 6.84 + 11 * .88, p0=100 * 2.1 / 42, pk=100 * 11 / 290,
        tot=100 * 13.1 / 332)
    dp = [(1.51 - log10(c)) / .0035 for c in (.4, .8)]
    slope = (dp[0] - dp[1]) / 4
    say("ex furan", d0=dp[0], d1=dp[1], slope=slope, years=(dp[1] - 250) / slope)
    gain = 6 * .002 * (26 - 3) * 7 / 30.4 * 130.166
    say("ex bushing", months=23 * 7 / 30.4, event=23 * 7 / 30.4 * 130.166, gain=gain,
        cost=25 * .1058)
    lw = 70 + 20 * log10(2) + 8 + 10 * log10(3)
    say("ex sound", lw=lw, at250=lw - 20 * log10(250) - 8 - .5)
    say("ex bund", v=1.1 * 30 + .06 * 80, ls=30000 / 900)
    ei = 70e9 * 1.9635e-6
    say("ex tube", span=(384 * ei / (1000 * 46.93)) ** (1 / 3))
    say("ex altitude", d=exp(-1800 / 8150), kv=750 / exp(-1800 / 8150))
    say("ex critique", wrong=89 * 8.76, right=14 * 8.76 + 75 * .1466 * 8.76)
    low, high = (2 * .01 * (c - 1178) for c in (1681, 3262))
    say("ex pool", low=low, high=high, share=(20 - low) / (high - low), event=1681 - 1178)
    zt = 63 / 1000 + .12
    say("ex battery half", mw=(53.0 + 20), limit=57.7, z=zt)
    q30 = 60 * sqrt(1 / .95 ** 2 - 1)
    for n, rows in (("two40", 40), ("two50", 50)):
        t = .12 * (60 / .95) ** 2 / (2 * rows)
        s = hypot(60, q30 + t)
        say(f"ex design {n}", q=q30 + t, s=s, half=s / 2, k=s / 2 / rows,
            one=rows * 60 / s)


def main() -> None:
    LINES.clear()
    steps()
    project()
    answers()
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(LINES))


if __name__ == "__main__":
    main()
