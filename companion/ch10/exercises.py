"""Every number in the answers of the chapter 10 exercises and self-tests.

    python -m companion.ch10.exercises
"""
import math
from pathlib import Path

OUT = Path(__file__).with_name("expected") / "exercises.txt"
A, IL, I0, RS, RSH = 1.8033, 13.9965, 1.311e-11, 0.1719, 145.7
VOC, VMP, ISC, IMP = 49.90, 41.96, 13.98, 13.11
rad, sin, cos, tan = math.radians, math.sin, math.cos, math.tan


def voc(n, t, v=VOC, mu=-0.0027):
    return n * v * (1 + mu * (t - 25))


def power(g, t, p=550, gamma=-0.0035):
    return p * g / 1000 * (1 + gamma * (t - 25))


def t_cell(g, ta, v, u0=25.0, u1=6.84):
    return ta + g / (u0 + u1 * v)


def a0(tilt, gcr):
    b = rad(tilt)
    return math.degrees(math.atan(sin(b) / (1 / gcr - cos(b))))


def shade(tilt, gcr, prof):
    return max(0, 1 - sin(rad(prof)) / gcr / sin(rad(prof + tilt)))


def pitch(tilt, prof, length=4.556):
    return length * (cos(rad(tilt)) + sin(rad(tilt)) / tan(rad(prof)))


def t_star(cost, price, energy, rate=0.003, eta=0.95):
    return math.sqrt(2 * cost / (price * energy * rate * (2 / eta - 1)))


def accept(n, c, p):
    return sum(math.comb(n, k) * p**k * (1 - p)**(n - k) for k in range(c + 1))


def u_mean(u_cal, s, n):
    return 2 * math.hypot(u_cal, s / math.sqrt(n))


def results() -> dict:
    r = {}
    # self-tests
    r["s eta 0.85"] = 0.85 * 42.2 * 0.6931 * 0.7887 / 100
    r["s voc 100"] = VOC - A * math.log(10)
    r["s ff"] = 500 / (49.9 * 13.9)
    r["s rs double"] = IMP**2 * RS
    r["s gamma 0.26"] = (1 - .0026 * 35) / (1 - .0035 * 35)
    r["s faiman"] = t_cell(800, 10, 5)
    r["s iam 45"] = 1 - 0.05 * (1 / cos(rad(45)) - 1)
    r["s bifacial"] = 0.70 * 0.25
    r["s third-cut"] = 1 / 9
    r["s 12 cells"] = 11 * 0.607 - 10.45
    r["s floor yr 5"] = 550 * (0.98 - 0.0055 * 4)
    r["s winter beam"] = (700 * .4, 700 * .8)
    r["s tilt 15"] = 1 - 2042 / 2086
    r["s a0 0.5"] = a0(25, 0.5)
    r["s 52 V"] = (voc(1, -20, 52.0, -0.0025), 1500 / voc(1, -20, 52, -.0025))
    r["s 48 h"] = 48 * 40 / 113000
    r["s reverse 16"] = 15 * 17
    r["s cable 6"] = IMP * (1.411 - 0.673 + 0.673 * 4 / 6) / 1091
    r["s insulation"] = 300e6 / 2000
    r["s 28 strings"] = (420 / 28, 28 * ISC * 1.25)
    r["s water"] = 109200 / 2 * 1.5 / 1000
    r["s storm 10"] = 16380 / (0.10 * 0.95 * 309 * 50)
    r["s storm table"] = [16380 / (x * .95 * 309 * 50) for x in (.02, .05, .1, .2)]
    r["s storm 10, 70 u"] = 16380 / (0.10 * 0.95 * 309 * 70)
    r["s cable parts"] = [x * p for x in (1, .7) for p in (
        100 * IMP * .673 / 1091, 100 * IMP * .738 / 1091)]
    r["s robot half"] = 109932 / 2 * 9.108 / 2100
    r["s snow 8"] = 16 * 0.9 * 250 / 116000
    r["s 538"] = 538 + 9.2
    r["s field"] = 360 / power(700, 40, 1)
    r["s 2 pallets"] = 177 * 62 / 109200
    r["s gamma chain"] = 1854 * 0.968 / 0.956
    # steps
    r["int-2"] = (a0(20, .45), shade(20, .45, 10))
    r["int-3"] = (t_star(3276, 70, 350, eta=.90),
                  0.3 * t_star(3276, 70, 350, eta=.90) / .90)
    # exercises
    r["7"] = (1240 / 1.12, 1240 / 1.7)
    r["8"] = (1 - math.exp(-850 * 0.013), 1 - math.exp(-64 * 0.013),
              1 - math.exp(-64 * 0.026))
    r["9"] = (A * math.log(0.2), A * math.log(IL / (I0 / 10)))
    i = 13.0
    for _ in range(12):
        vd = 38 + i * RS
        i = IL - I0 * (math.exp(vd / A) - 1) - vd / RSH
    r["10"] = (i, 38 * i)
    t = t_cell(800, 30, 3)
    r["11"] = (t, power(800, t))
    r["12"] = 72 * 12.0**2 * 0.0010 * (1, .25)[0], 72 * 144 * .001 / 4
    r["13"] = (15 * 0.607 - 10.45, 10.45 * 12.5)
    r["14"] = (550 * (0.98 - 0.0055 * 14), 480 * .025)
    r["15"] = (accept(80, 2, 0.01), accept(80, 2, 0.05))
    b = rad(30)
    beam = 800 * 0.95
    sky = 120 * (0.6 * 0.95 / 0.70 + 0.4 * (1 + cos(b)) / 2)
    gnd = 0.2 * 680 * (1 - cos(b)) / 2
    r["16"] = (beam, sky, gnd, beam + sky + gnd)
    r["17"] = (a0(30, .45), shade(30, .45, 12), pitch(30, 25))
    r["18"] = 0.5 * 22.5 * 0.015**2, 0.5 * 22.5 * 0.03**2
    r["19"] = (voc(1, -30), 1500 / voc(1, -30), VMP * (1 - .0035 * 40),
               933 / (VMP * (1 - .0035 * 40)),
               (933 + 18.5) / (VMP * (1 - .0035 * 40)))
    r["20"] = (23 * ISC, 24 * ISC, 17 * 24 * ISC,
               (94 * 300 / (17 * 24 * ISC))**2)
    r["21"] = (t_star(16380, 50, 350, .0015), .15 * t_star(16380, 50, 350, .0015) / .95)
    r["22"] = (u_mean(4.4, 5.0, 25), 539 + u_mean(4.4, 5.0, 25))
    f = .965 * .99 * .93 * .975 * .975 * .98
    r["23"] = (f, 1900 * f, 1900 * f * 20 / 1000)
    r["24"] = (1.5 * 17.5, 1.5 * 17.5 > 25)
    hot = VMP * (1 - .0035 * 53)
    r["29"] = (1500 / voc(1, -5), voc(27, -5), 26 * hot - 18.5, 27 * hot - 18.5,
               3000 / (27 * .55), 200 * 27 * .55)
    r["30"] = (pitch(25, 18), pitch(25, 18) - 4.556 * cos(rad(25)),
               6.5 + 4.556 * cos(rad(25)), 4.556 / (6.5 + 4.556 * cos(rad(25))))
    r["31"] = [accept(125, c, .01) for c in (2, 3)], [
        accept(125, c, .05) for c in (2, 3)], (accept(200, 5, .01), accept(200, 5, .05))
    r["33"] = 22.5 * .05**2 / 8, 22.5 * .10**2 / 8
    vt = 0.02569
    for v in (.693, .76):
        r[f"34 {v}"] = (-(1.21 + 3 * vt - v) / 298 * 1000,
                        -(1.21 + 3 * vt - v) / 298 / v * 100)
    peak = 0.3 * 10 / 0.85
    r["35"] = (peak, .15 * peak, (peak + .15 * peak) / 2)
    return r


if __name__ == "__main__":
    lines = []
    for k, v in results().items():
        v = v if isinstance(v, tuple) else (v,)
        lines.append(f"{k}: " + ", ".join(
            " ".join(f"{y:.5g}" for y in x) if isinstance(x, (list, tuple)) else f"{x:.5g}"
            for x in v))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
