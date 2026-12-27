"""Chapter 13 (rewrite): step examples, project sheet and exercise answers.

Every value is computed here from the data printed in the exercise, not from
the lesson program, so that a reader can repeat it with a calculator.
Run: python -X utf8 -m companion.ch13.exercises
"""
import math

G, RD = 9.81, 287.0
ln, exp, sqrt = math.log, math.exp, math.sqrt


def rss(*parts):
    return sqrt(sum(p * p for p in parts))


def shear(v1, v2, z1, z2):
    return ln(v2 / v1) / ln(z2 / z1)


def hub_air(p, t_c, dz, lapse=0.0065):
    t0 = t_c + 273.15
    top = t0 - lapse * dz
    p_hub = p * exp(-G * dz / (RD * (t0 + top) / 2))
    return p_hub, p_hub * 100 / (RD * top), p * 100 / (RD * t0)


def vector_mean(deg):
    s = sum(math.sin(math.radians(d)) for d in deg)
    c = sum(math.cos(math.radians(d)) for d in deg)
    return math.degrees(math.atan2(s, c)) % 360


def project():
    """Sheet GEN-013: hub 120 m."""
    v = 7.248 * 1.2 ** 0.2345
    p50 = 205.5                                 # hour by hour, table of the hubs
    check = 191.9 * (1 + 1.82 * (v / 7.248 - 1))        # by hand, a little high
    uv = rss(1.0, 1.0, 2.0, 2.6 / sqrt(20), 3 * ln(1.2))
    ue = 1.69 * uv
    one = rss(ue, 1.69 * 2.6)
    return {"v": v, "check": check, "p50": p50, "uv": uv, "ue": ue,
            "p90": p50 * (1 - 1.2816 * ue / 100), "u1": one,
            "p90_1": p50 * (1 - 1.2816 * one / 100),
            "height": 3 * ln(1.2)}


def step_2():
    v = 6.8 + 3.5 / 3.1 * 0.2
    p50 = 150 * (1 + 1.7 * (v / 6.8 - 1))
    uv = rss(1.2, 0.8, 2.5, 3.5 / sqrt(10))
    return v, p50, 1.7 * uv, p50 * (1 - 1.2816 * 1.7 * uv / 100)


def step_3():
    a = shear(6.10, 6.72, 60, 90)
    part = ln(110 / 90) / ln(90 / 60)
    return a, 1.02 * 6.72 * (110 / 90) ** a, part, rss(2.6, part)


def answers():
    a = {}
    a[11] = 1.9 * 1.5
    s = shear(6.2, 7.1, 50, 90)
    a[12] = (s, 7.1 * (140 / 90) ** s)
    dth = 1.2 + 0.0098 * 80
    a[13] = (dth, G * dth * 80 / (276.75 * 3.5 ** 2))
    a[14] = (vector_mean([340, 20, 40]), 400 / 3)
    a[15] = 100 * ((1 + 0.45 * (0.45 - 1) / 8 * (82 / 120) ** 2) - 1)
    a[16] = (1.54 / 14, 1 + 2.6 * 1.54 / 14, 14 + 2.6 * 1.54)
    a[17] = hub_air(860, 20, 118)
    a[18] = (3.24, 3.24 / 5, 1.6 * 3.24 / 5)
    f = (9.0 - 0.20) / 0.0470
    a[19] = (f, 0.0462 * f + 0.25)
    a[20] = 100 * (1 - 0.872 / 0.948)
    si, co = math.sin(math.radians(28)), math.cos(math.radians(28))
    u = 8.70 / (2 * si)
    a[21] = (u, 0.50 / (2 * co), -0.15 * co / (2 * si),
             -0.15 * co / (2 * si) / u * 100)
    kept = (7.0, 14 * 0.96)
    a[22] = (sum(kept) / 24 * 100, (kept[0] * 8.4 + kept[1] * 6.6) / sum(kept),
             (84 + 14 * 6.6) / 24)
    a[24] = (3.5 * ln(140 / 90), 90 * exp(0.9 / 3.5))
    k = 3.9 / 3.4
    a[25] = (7.9 - 0.2 * k, 7.9 - 0.2 * 0.9 * k, 0.9 * 3.9)
    a[26] = 210 * (1 + 1.5 * (a[25][0] / 7.9 - 1))
    uv = rss(1.2, 0.8, 1.8, 4 / sqrt(10))
    a[27] = (4 / sqrt(10), uv, 1.5 * uv,
             a[26] * (1 - 1.2816 * 1.5 * uv / 100),
             a[26] * (1 - 1.2816 * rss(1.5 * uv, 6) / 100))
    a[28] = 24 + 1.3 * ln(60 / 15 * 50)
    a[29] = 0.118 + 1.28 * 0.025
    a[30] = 9000 * 60 * 25 / 10 / 20 / 1000
    a[41] = 100 * (-1 / 32) * 0.75 ** 2
    x = [ln(z) for z in (60, 80, 100)]
    m = sum(x) / 3
    sxx = sum((q - m) ** 2 for q in x)
    a[42] = (sxx, ln(0.98) * (x[1] - m) / sxx, -ln(0.98) / ln(100 / 80))
    a[43] = (sqrt((1 + 0.8) / 2), sqrt(0.5))
    half = math.radians(30)
    a[44] = (9.40 / (2 * math.sin(half)), 0.80 / (2 * math.cos(half)), 12 * (140 / 80) ** 2)
    a[45] = (-0.3 * co / (2 * si), 0.3 * co / (2 * si) / 8 * 100,
             1.5 * 0.3 * co / (2 * si) / 8 * 100,
             -0.3 / (2 * math.tan(math.radians(35))))
    dth = -1.0 + 0.0098 * 70
    a[46] = (dth, G * dth * 70 / (287.65 * 0.9 ** 2))
    a[47] = (0.3 * sqrt(2), 0.3 * sqrt(2) / 2.40 * 100)
    a[48] = (20 * (1 + 2.7 * 0.12), (1 + 2.7 * 0.12) ** 2)
    k = (18.2 - 13) / 1.7
    a[49] = (k, 22 * (1 + k * 0.11))
    a[50] = (0.985 * (1 + 0.04 / 3) / 1.04, 100 * ((1 + 0.04 / 3) / 1.04 - 1),
             150 * ((1 + 0.04 / 3) / 1.04 - 1))
    before, after = (1.01, 1.00, 0.99, 1.00, 1.01), (0.97, 0.96, 0.97, 0.98, 0.97)
    a[51] = (sum(before) / 5, sum(after) / 5, 100 * (sum(after) / sum(before) - 1))
    a[54] = tuple(q for c in (1.2, 2.5) for q in (
        c / 100 * 9.5, c / 100 * 9.5 / sqrt(3) / 9 * 100,
        rss(0.6, c / 100 * 9.5 / sqrt(3) / 9 * 100)))
    a[56] = (180 * (1 - 1.2816 * 0.05), rss(5, 6), 180 * (1 - 1.2816 * rss(5, 6) / 100))
    return a


if __name__ == "__main__":
    print("project", {k: round(v, 3) for k, v in project().items()})
    print("step 2", [round(v, 3) for v in step_2()])
    print("step 3", [round(v, 3) for v in step_3()])
    for n, v in answers().items():
        v = v if isinstance(v, tuple) else (v,)
        print(n, [round(q, 4) for q in v])
