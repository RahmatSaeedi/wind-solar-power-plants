"""Chapter 24: answers of the exercises and of the worked steps.

    python -m companion.ch24.exercises   ->   expected/exercises.txt
Written with plain formulas, so that they also check lessons.py.
"""
import math
from pathlib import Path

HERE = Path(__file__).parent
S3 = math.sqrt(3)
AL, CU70 = 0.00403, 1 + 0.00393 * 50
OUT: list[str] = []


def say(name: str, **v) -> None:
    line = f"{name}: " + ", ".join(f"{k}={x:.5g}" if isinstance(x, float) else f"{k}={x}" for k, x in v.items())
    OUT.append(line)


def hot(r20: float, t: float) -> float:
    return r20 * (1 + AL * (t - 20))


def calculations() -> None:
    say("ex11", r=hot(.0778, 75))
    say("ex12", t=1.2 / (2 * math.pi) * math.log(4 * 1.2 / .092))
    f = .97 * .88 * .85 * math.sqrt(55 / 70)
    say("ex13", ground=math.sqrt(55 / 70), f=f, a=520 * f)
    dv = S3 * 292 * 2.4 * (.101 * .95 + .108 * .312)
    say("ex14", v=dv, pct=dv / 330, kw=3 * .101 * 2.4 * 292 ** 2 / 1000)
    say("ex15", mwh=3 * .101 * 1.5 * (300 ** 2 * 2000 + 150 ** 2 * 3000) / 1e6)
    say("ex16", mm2=8000 * math.sqrt(.4) / 143)
    say("ex17", s=(94 * 240 / 12500) ** 2)
    a = .3 * 85 * 100 * math.exp(.3 * math.pi / 3) + .3 * 85 * 300
    b = .3 * 85 * 300 * math.exp(.3 * math.pi / 3) + .3 * 85 * 100
    say("ex18", bend=math.exp(.3 * math.pi / 3), near=a / 1000, far=b / 1000)
    say("ex19", ecc=100 * (8.5 - 7.7) / 8.5, cpk=(8.8 - 8.3) / (3 * .12), low=(8.3 - 7.6) / (3 * .12))
    say("ex20", m=165 * 9.6 / 2)
    say("ex21", short=math.ceil(3.2 / .5) - 1, long=math.ceil(3.2 / 1.2) - 1, saved=4 * .002 * 25)
    k = 1.02 + .98 * math.exp(-3 / 20)
    say("ex22", kappa=k, kap=k * math.sqrt(2) * 16)
    say("ex23", kn=2e-7 * 40e3 ** 2 / .2 / 1000)
    say("ex24", ka2=3000 * .25 + 5 * 144, pct=100 * (3000 * .25 + 5 * 144) / 18750)
    say("ex25", n=math.ceil(1.25 * 1300 / 300))
    z = .024 + 2 * .18 * .727 * CU70
    say("ex26", z=z, a=230 / z)
    say("ex27", dv=8 * 300 * .022 / 4, v=96.2 - 8 * 300 * .022 / 4)
    say("ex28", m=11 * 320 ** 2 / (8 * 20e3))
    e = 2 * math.pi * 50 * 2e-7 * math.log(280 / 105)
    say("ex29", v=e * 400 * 600)
    say("ex30", a=math.sqrt((50 + 9 - 12) / .122e-3))
    say("ex31", thin=300 * .1058 + 260 * .07, thick=380 * .1058 + 120 * .07)
    say("ex32", need=1000 * 30 / (S3 * 33 * .95), share=100 * 351 / (1000 * 30 / (S3 * 33 * .95)),
        mw=5 * 351 / (5000 / (S3 * 33 * .95)))
    # more: exercises added in round two (short lessons turned into exercises)
    say("ex bar", w=2500 ** 2 * .0222 / 1000 * 1.067, half=2 * 1250 ** 2 * .0222 / 1000 * 1.067)
    say("ex room", m3h=6650 * 3600 / (1.05 * 1005 * 10), m3h5=6650 * 3600 / (1.05 * 1005 * 5))
    say("ex earth bar", s1=25000 / 143, s3=25000 * math.sqrt(3) / 143)
    say("ex neutral", ratio=1.5 / math.sqrt(1.25))
    say("ex spring", first=120 + 300 + 120, second=2 * 420 + 120)


def self_tests() -> None:
    say("st a1", r=hot(.0778, 90))
    say("st a2", ts=100 * (math.log(8 / .121) / math.log(4 / .121) - 1), i=1 / math.sqrt(2))
    say("st a3", f=math.sqrt(50 / 70), alone=520 * .97 * .88 * .93)
    say("st a7", cu=143 * 35 / math.sqrt(.5) / 1000)
    say("st a8", a400=520 * .97 * .93 * .85)
    say("st a9", w=76.3 / 2)
    say("ex40", v=S3 * 292 * .854 * (.101 * .95 + .108 * .312), cut=.854 * 1.02)
    say("st b2", sigma=.6 / 4)
    say("st b3", e90=math.exp(.2 * math.pi / 2))
    say("st b4", n=29 * .01 * 25)
    say("st b5", m=165 * 13.3 / 2)
    say("st c2", ip=1.81 * math.sqrt(2) * 20)
    say("st c5", heat=.25 * math.sqrt(2))
    say("st c6", n=12 ** 2 / .4 ** 2)
    say("st c7", bar=1.4 * 273 / 293)
    say("st c8", k=5 / .4 ** 2)
    say("st e1", mm2=9450 * math.sqrt(.02) / 143, water50=100 * S3 * 68 * .15 * .463 / 400)
    say("st e3", torque=.85 ** 2)
    say("st e4", v=96.2 - 5 * 240 * .022 / 2.5)
    say("st f1", need=1000 * 30 / (S3 * 33 * .95), three=182.1 + 2 * 39.9, four=192.2 + 2 * 36.8)
    say("st f3", h=.0141 * 96, a=33.8 * 30 / 7.06)
    say("st f4", v=.02835 * 300)
    say("st f5", m=11 * 300 ** 2 / (8 * 22e3))
    say("st f6", a=90e3 / (S3 * 132 * .95))
    say("st f7", r=200 / 30, wind=(4 / 3) ** 2)


def worked() -> None:
    """Integrated examples 1 to 3 and the project step."""
    # 1: feeder PVF3, three blocks, first section 1.66 km under the track
    i, need = 15e3 / (S3 * 33 * .95), 15e3 * 1.0576 / (S3 * 33 * .95)
    say("int1", i=i, need=need, full=100 * need / 307, kv=S3 * need * 1.657 * (.101 * .95 + .108 * .312),
        pct=S3 * need * 1.657 * (.101 * .95 + .108 * .312) / 330, mm2=12500 / 94, bend=15 * .106,
        cut=1.657 * 1.02)
    # 2: a pump 220 m from the board, 45 A
    for mm, r20 in ((25, .727), (35, .524), (50, .387)):
        r = r20 * CU70
        z = .024 + 2 * .22 * r
        say(f"int2 {mm}", r=r, pct=100 * S3 * 45 * .22 * (r * .85 + .08 * .527) / 400, z=z, a=230 / z)
    # 3: crossing span 340 m at 75 C, and the attachment height
    f0 = 11 * 340 ** 2 / (8 * 19e3)
    l0 = 340 + 8 * f0 ** 2 / 1020
    f1 = math.sqrt(3 * 340 * (l0 - 340 + l0 * 19e-6 * 60) / 8)
    say("int3", f0=f0, l0=l0, extra=l0 * 19e-6 * 60, f1=f1, height=7 + f1 + 2)


def main() -> None:
    OUT.clear()
    for f in (calculations, self_tests, worked):
        f()
    text = "\n".join(OUT) + "\n"
    (HERE / "expected" / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
