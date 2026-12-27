"""Chapter 36 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet CY-001.

    python -m companion.ch36.lessons

Writes expected/lessons.txt and diagrams/data/ch36-r-*.csv. The first-draft
programs stay as they were (chapter 59 and appendix X use their results).
Corrected here:
- zones and devices follow the rewritten chapter 35: no battery in the base
  plan, ten PV inverters, 86 addresses, 38 network devices;
- the permitted conversations hold every function the plant needs: grid
  centre, clocks, forecast, logs, accounts, settings, the maker's copy
  (default deny would have blocked them);
- the pair of firewalls stands at the outer border; between the plant's own
  subnets the core switches keep a second short list;
- a rule hidden behind an earlier one has zero hits (first match wins);
- roles are those of chapter 35: maintenance has no command;
- without a plant controller wind and sun fall back to their own limits; the
  loss is counted for each part, hour by hour, at 70 u/MWh;
- the time until the operator sees the plant is counted along the chain of
  dependencies and compared with one target from the event;
- a restore test is averaged over its interval;
- failures shared by both firewalls are counted, with their own repair time.
Teaching values A-401 to A-408. All data are synthetic tables inside this
program: nothing here opens a network connection or touches a device.
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from companion.ch36.common import DATA, EXPECTED
from plantp import ot_security as ot

OUT: list[str] = []
PRICE = 70.0                                   # u/MWh, teaching price


def say(key: str, /, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(
        f"{k}={v:.6g}" if isinstance(v, (int, float, np.floating, np.integer)) else f"{k}={v}"
        for k, v in kw.items()))


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(f"{x:.6g}" for x in r) + "\n")


# ---- A: what is protected ------------------------------------------------
ZONES = {"substation": 30, "turbines": 24, "inverters": 20, "control": 12}
SIDES = ("control", "middle", "office", "vendor", "grid centre", "weather service")   # at the border
FIELD = ("turbines", "inverters", "substation")
TALKS = [  # from, to, service, guard, does the sender prove who it is?
    ("control", "turbines", "read", "core", False),                  # 1
    ("control", "inverters", "read", "core", False),
    ("control", "substation", "telecontrol", "core", False),         # values, events, switch commands
    ("control", "turbines", "command", "core", False),
    ("control", "inverters", "command", "core", False),
    ("control", "all field", "time", "core", False),
    ("control", "all field", "settings", "core", True),              # 7: engineering station
    ("all field", "control", "log", "core", False),                  # append only
    ("all field", "control", "login", "core", True),
    ("fire panel", "control", "news", "own", False),                 # 10
    ("grid centre", "control", "telecontrol", "border", False),      # 11: cap in, measurements back
    ("control", "middle", "copy", "border", True),
    ("control", "middle", "fetch", "border", True),                  # checked files, forecast
    ("control", "middle", "time", "border", False),
    ("middle", "control", "log", "border", False),                   # 15
    ("middle", "control", "login", "border", True),
    ("middle", "control", "session", "border", True),
    ("office", "middle", "copy-read", "border", True),
    ("office", "middle", "file-in", "border", True),
    ("vendor", "middle", "session", "border", True),                 # 20
    ("vendor", "middle", "file-in", "border", True),
    ("vendor", "middle", "copy-read", "border", True),               # copy of the inverter data
    ("middle", "weather service", "forecast", "border", True)]       # 23


def hourly() -> np.ndarray:
    """Net export of the data year (MW each hour), model 15.1. The model takes
    minutes to run, so its result is kept in a file; delete it to run again."""
    kept = EXPECTED / "net_hourly.csv"
    if not kept.exists():
        from companion.ch15.sources import plant_year
        rows = "".join(f"{x:.4f}" + chr(10) for x in plant_year()["net"])
        kept.write_text("mw" + chr(10) + rows, encoding="utf-8", newline=chr(10))
    return np.loadtxt(kept, skiprows=1)


LIMITS = (27.3, 22.7)                          # MW, wind and sun: local limits, assumption of this chapter


def parts() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hourly wind and sun at the units (MW) and the hours without a grid."""
    kept = EXPECTED / "parts_hourly.csv"
    if not kept.exists():
        from companion.ch15.sources import plant_year
        y = plant_year()
        rows = "".join(f"{a:.5f},{b:.5f},{int(c)}" + chr(10) for a, b, c in zip(y["w_av"], y["pv_av"], y["outage"]))
        kept.write_text("wind,sun,outage" + chr(10) + rows, encoding="utf-8", newline=chr(10))
    d = np.loadtxt(kept, skiprows=1, delimiter=",")
    return d[:, 0], d[:, 1], d[:, 2] > .5


def at_the_grid(wind, sun, outage) -> np.ndarray:
    """Net export after the losses and own use of model 15.1 and the cap."""
    from companion.ch15.sources import ModelConfig
    c = ModelConfig()
    mv = wind + sun
    p = mv - c.noload_mw - c.loadloss * mv ** 2 / 100 - c.aux_wind_mw - c.aux_pv * sun
    p = np.minimum(p, c.export_mw)
    return np.where(outage, np.minimum(p, 0.), p)


DAY = 62                                       # the day of the picture


def money() -> None:
    net = hourly()
    e = net.sum()
    pooled = np.clip(net - 50., 0, None)
    wind, sun, outage = parts()
    cut_w, cut_s = np.clip(wind - LIMITS[0], 0, None), np.clip(sun - LIMITS[1], 0, None)
    lost = at_the_grid(wind, sun, outage) - at_the_grid(wind - cut_w, sun - cut_s, outage)
    say("year", gwh=e / 1e3, mean_mwh=e / 8760)
    d5 = 120
    c_stop = np.concatenate([[0], np.cumsum(net)])
    c_lim = np.concatenate([[0], np.cumsum(lost)])
    stop = c_stop[d5:] - c_stop[:-d5]
    lim = c_lim[d5:] - c_lim[:-d5]
    say("5 days stopped", mwh=stop.mean(), u=stop.mean() * PRICE, worst_mwh=stop.max(),
        worst_u=stop.max() * PRICE, hand=e / 73)
    say("5 days at local limits", mwh=lim.mean(), u=lim.mean() * PRICE, worst_mwh=lim.max(),
        worst_u=lim.max() * PRICE, share_hours=(lost > 1e-6).mean())
    say("loss an hour", at_units=(cut_w + cut_s).mean(), at_grid=lost.mean(), of_stop=lost.mean() / net.mean(),
        pooled=pooled.mean(), pooled_hours=(net > 50).mean(), pooled_5_days=pooled.mean() * 120 * PRICE,
        half_of_the_mean=e / 8760 / 2)
    day = slice(24 * DAY, 24 * DAY + 24)
    csv("ch36-r-limit.csv", "h,wind,sun,wcut,scut", [
        (h + .5, w, s, min(w, LIMITS[0]), min(s, LIMITS[1])) for h, (w, s) in enumerate(zip(wind[day], sun[day]))])
    for h in (2, 7, 9, 12):
        w, s = (round(float(x[24 * DAY + h])) for x in (wind, sun))
        say(f"day at {h} h", wind=w, sun=s, pooled=max(w + s - 50, 0), separate=max(w - 27.3, 0) + max(s - 22.7, 0))
    say("day", wind=cut_w[day].sum(), sun=cut_s[day].sum(), pooled=np.clip(wind + sun - 50, 0, None)[day].sum())
    say("controls", year=60_000, stop_every=stop.mean() * PRICE / 60_000, limited_every=lim.mean() * PRICE / 60_000)


def reach() -> None:
    n = sum(ZONES.values())
    pairs = {frozenset((a, b)) for x, y, *_ in TALKS for a in (FIELD if x == "all field" else (x,))
             for b in (FIELD if y == "all field" else (y,))}
    say("zones", ot_devices=n, rows=len(TALKS), conduits=len(pairs), pairs_flat=n * (n - 1) // 2,
        with_battery=n + 24, core=sum(t[3] == "core" for t in TALKS), crossing=sum(t[3] == "border" for t in TALKS),
        no_login=sum(not t[4] for t in TALKS))


def risks() -> None:
    rows = {"vendor path always open": (4, 4, 2, 4), "test rule never removed": (4, 5, 1, 5),
            "backup never restored": (3, 4, 1, 4), "shared account": (4, 2, 1, 2),
            "file by USB stick": (4, 3, 2, 3), "unsupported system": (3, 3, 2, 3)}
    for k, (l1, s1, l2, s2) in rows.items():
        a, b = ot.risk_score(l1, s1), ot.risk_score(l2, s2)
        say(f"risk {k}", before=a, band=ot.risk_band(a), after=b, band_after=ot.risk_band(b))


def expected_loss() -> None:
    for k, loss, p0, p1, cost in (("vendor path", 100_000, .20, .04, 15_000),
                                  ("backup fails", 150_000, .05, .01, 8_000),
                                  ("test rule", 80_000, .10, .025, 2_000)):
        say(f"ale {k}", before=loss * p0, after=loss * p1, saved=loss * (p0 - p1), cost=cost,
            net=loss * (p0 - p1) - cost, break_even=cost / loss / (1 - p1 / p0))
    say("rare", none_in_25=math.exp(-.05 * 25), none_in_5_at_005=math.exp(-.25),
        upper_after_5_quiet=-math.log(.05) / 5, saved_low=150_000 * .02 * .8, saved_high=150_000 * .15 * .8)


# ---- B: architecture -----------------------------------------------------
RULES = [  # id, src, dst, service, action, purpose: first match wins
    dict(id="1", src="grid centre", dst="control", service="telecontrol", action="allow", purpose="cap"),
    dict(id="2", src="control", dst="middle", service="copy", action="allow", purpose="historian copy"),
    dict(id="3", src="office", dst="middle", service="copy-read", action="allow", purpose="reports"),
    dict(id="4", src="vendor", dst="middle", service="session", action="allow", purpose="support"),
    dict(id="5", src="middle", dst="control", service="session", action="allow", purpose="support"),
    dict(id="6", src="any", dst="any", service="any", action="allow", purpose=""),
    dict(id="7", src="office", dst="control", service="file-share", action="allow", purpose="old"),
    dict(id="8", src="control", dst="middle", service="fetch", action="allow", purpose="checked files"),
    dict(id="9", src="any", dst="any", service="any", action="deny", purpose="default deny")]
SEEN = [  # one synthetic week at the boundary
    ("grid centre", "control", "telecontrol", 7 * 8640), ("control", "middle", "copy", 7 * 1440),
    ("office", "middle", "copy-read", 4_200), ("vendor", "middle", "session", 2),
    ("middle", "control", "session", 2), ("office", "control", "file-share", 14),
    ("inverters", "maker cloud", "telemetry", 10 * 7 * 1440), ("control", "middle", "fetch", 3)]


# [start: match]
def first_match(rules, src, dst, service):
    """The first rule that fits decides; the rest are never read."""
    for r in rules:
        if all(r[k] in ("any", x) for k, x in
               (("src", src), ("dst", dst), ("service", service))):
            return r
    return None
# [end: match]


def hits(rules) -> dict[str, int]:
    n = {r["id"]: 0 for r in rules}
    for s, d, v, k in SEEN:
        r = first_match(rules, s, d, v)
        n[r["id"]] += k
    return n


def rule_review() -> None:
    h = hits(RULES)
    say("hits", **{f"r{k}": v for k, v in h.items()})
    found = ot.review_rules([dict(r, hits=h[r["id"]]) for r in RULES])
    say("findings", **{k: " ".join(v) for k, v in found.items()})
    good = [r for r in RULES if r["id"] not in "67"]
    say("after", **{f"r{k}": v for k, v in hits(good).items()})
    table = {t[:3] for t in TALKS if t[3] == "border"}
    services = sorted({t[2] for t in table} | {"file-share", "telemetry"})
    say("services at the border", n=len(services), names=" ".join(services))
    full = [dict(id=str(i), src=a, dst=b, service=c, action="allow", purpose="row") for i, (a, b, c) in
            enumerate(sorted(table))] + good[-1:]
    for name, rs in (("before", RULES), ("cleaned", good), ("complete", full)):
        ok = {(a, b, s) for a, b, s in itertools.product(SIDES, SIDES, services)
              if a != b and first_match(rs, a, b, s)["action"] == "allow"}
        say(f"open ways {name}", n=len(ok), wanted=len(table), extra=len(ok - table), missing=len(table - ok))


def rule_ageing() -> None:
    curves = []
    for label, per in (("never", None), ("yearly", 12), ("quarterly", 3)):
        live, dead, total, curve = 0., 0., 0., [0.]
        for m in range(1, 61):
            live, dead = live * .97 + 4, dead + live * .03
            if per and m % per == 0 and m < 60:
                dead = 0.
            total += dead
            curve.append(dead)
        curves.append(curve)
        say(f"rules {label}", live=live, dead=dead, share=dead / (live + dead), mean_dead=total / 60)
    csv("ch36-r-ageing.csv", "month,never,year,quarter", zip(range(61), *curves))
    say("rules limit", live=4 / .03, live_60=4 * (1 - .97 ** 60) / .03, all_added=240)


ROLES = {"viewer": {"view"}, "operator": {"view", "ack", "command"}, "maintenance": {"view", "ack"},
         "control engineer": {"view", "ack", "settings"}, "vendor": {"view"}}
USERS = {"op-1": ("operator", {"view", "ack", "command"}),
         "op-2": ("operator", {"view", "ack", "command", "settings"}),
         "mnt-1": ("maintenance", {"view", "ack", "command"}),
         "eng-1": ("control engineer", {"view", "ack", "settings"}),
         "ven-1": ("vendor", {"view", "settings"}),
         "shift": ("operator", {"view", "ack", "command"})}
LAST_USE = {"op-1": 1, "op-2": 3, "mnt-1": 12, "eng-1": 40, "ven-1": 210, "shift": 0}


def accounts() -> None:
    ex = ot.excess_rights(USERS, ROLES)
    say("access", excess=" ".join(f"{u}:{'+'.join(sorted(v))}" for u, v in ex.items()),
        dormant=" ".join(ot.dormant(LAST_USE)))
    say("accounts", local=38 * 6, central=6, leaver_review_days=12 * 45, leaver_process=12)


def remote() -> None:
    say("remote", always=8760, asked=12 * 4, share=48 / 8760, forgotten_h=12 * .1 * 45 * 24,
        with_timeout=12 * .1 * 4, admin_always=3 * 8760, admin_asked=3 * 200)


def secrets() -> None:
    for k, a, n in (("8 lower case", 26, 8), ("12 letters and digits", 62, 12),
                    ("16 letters and digits", 62, 16), ("5 words of 2048", 2048, 5),
                    ("machine key", 2, 128)):
        say(f"secret {k}", bits=ot.entropy_bits(a, n), log10=n * math.log10(a))
    say("secret step", letter=math.log2(26), mixed=math.log2(62), eight_mixed=8 * math.log2(62),
        twelve_lower=12 * math.log2(26))
    w = {"service": (40, 365, .5), "local admin": (150, 365, .25), "vendor": (12, 90, .5),
         "certificates": (60, 730, 1.)}
    for k, (n, d, h) in w.items():
        say(f"rotation {k}", n=n, every=d, each=h, year=n * 365 / d * h)
    say("certificates", one_month=60, spread=60 / 24, a_year=30)
    say("rotation", n=sum(v[0] for v in w.values()), hours=sum(n * 365 / d * h for n, d, h in w.values()))


HARDEN = {"default passwords changed": 38, "unused services off": 34, "unused ports off": 33,
          "firmware as baseline": 36, "logs sent": 31, "time from plant clock": 37}


def harden() -> None:
    say("harden", devices=38, items=6 * 38, open=sum(38 - v for v in HARDEN.values()),
        share=1 - sum(38 - v for v in HARDEN.values()) / 228)


def logs() -> None:
    src = {"firewalls": (2, 400_000, 300), "switches": (30, 2_000, 250), "servers": (3, 80_000, 400),
           "jump host": (1, 10_000, 250)}
    tot = 0.
    for k, (n, e, b) in src.items():
        g = ot.log_volume_gb(n * e, b, 365)
        tot += g
        say(f"log {k}", per_day=n * e, gb=g)
    ev = sum(n * e for n, e, _ in src.values())
    say("log all", gb=tot, events_day=ev, events_month=30 * ev)
    say("clock", per_day=20e-6 * 86400, month=20e-6 * 30 * 86400)
    cov = {"substation": (30, 30), "turbines": (24, 14), "inverters": (20, 10), "control": (12, 12)}
    say("coverage", **{k: b / a for k, (a, b) in cov.items()},
        all=sum(b for _, b in cov.values()) / sum(a for a, _ in cov.values()))


def alerts() -> None:
    n, bad = 1_200_000, 25
    true, false = .96 * bad, .001 * (n - bad)
    say("alerts", true=true, false=false, all=true + false, right=true / (true + false),
        hours=(true + false) * 5 / 60, a_day=(true + false) / 30)
    f2 = .0001 * (n - bad)
    say("alerts tuned", false=f2, all=true + f2, right=true / (true + f2), hours=(true + f2) * 5 / 60)
    say("deny watch", mean=9.7, spread=3.3, limit=9.7 + 4 * 3.3, poisson=math.sqrt(9.7))
    say("unseen", daily=.5, weekly=3.5, monthly=15, quarterly=45)


# ---- C: return -----------------------------------------------------------
INSIDE = {  # hours: notice, spare machine, load system, load data, check (assumed)
    "server, new installation": (.2, 1.0, 1.0, 2.0, 2.0), "server, spare and image": (.2, 0., 1.0, 0., 2.0),
    "firewall": (.2, .5, .5, 0., 1.0), "firewall, spare with settings": (.2, 0., 0., 0., 1.0)}
STEPS = {"firewall": (2.2, []), "clock": (1.0, []), "key": (.5, []), "directory": (2.0, ["clock", "key"]),
         "servers": (6.2, ["directory"]), "screens": (2.0, ["servers", "directory"]),
         "historian": (22.0, ["directory"])}
CREW = ("firewall", "clock", "directory", "servers", "screens")     # the key comes with its holder


def ready(steps) -> dict[str, float]:
    """Earliest finish of each system: own hours after the last one it needs."""
    done: dict[str, float] = {}
    while len(done) < len(steps):
        for k, (h, need) in steps.items():
            if k not in done and all(n in done for n in need):
                done[k] = h + max([done[n] for n in need], default=0.)
    return done


def recovery() -> None:
    r = ready(STEPS)
    say("ready", **r, serial=sum(h for h, _ in STEPS.values()))
    for k, v in INSIDE.items():
        say(f"steps {k}", total=sum(v))

    def change(**kw):
        s = {k: (h, list(n)) for k, (h, n) in STEPS.items()}
        for k, v in kw.items():
            s[k] = v
        return s

    def end(x):
        return max(x["servers"], x["screens"])
    say("faster historian", screens=ready(change(historian=(11., ["directory"])))["screens"])
    early = (2.0, ["directory"])
    a = change(firewall=(1.2, []))
    b = change(screens=early)
    c = change(servers=(3.2, ["directory"]))
    d = change(firewall=(1.2, []), servers=(3.2, ["directory"]), screens=early)
    say("options", firewall=end(ready(a)), grid_link=ready(a)["firewall"], screens_early=end(ready(b)),
        server_image=end(ready(c)), all=end(ready(d)), screens_done=ready(d)["screens"], target=8)
    for name, s in (("first plan", STEPS), ("three changes", d)):
        one = sum(s[k][0] for k in CREW)
        say(f"one person, {name}", screens=one - s["firewall"][0], firewall_first=one)
    say("two people, three changes", end=max(two_people(d).values()), **two_people(d))


def two_people(steps) -> dict[str, float]:
    """One line of work each: clock, directory, servers; firewall, then screens."""
    first = steps["clock"][0]
    second = steps["firewall"][0]
    directory = max(first, steps["key"][0]) + steps["directory"][0]
    return {"firewall": second, "directory": directory, "servers": directory + steps["servers"][0],
            "screens": max(second, directory) + steps["screens"][0]}


def unusable(lam: float, n: float) -> float:
    """Mean chance that a copy cannot be used, over the time between two tests."""
    return 1 - (1 - math.exp(-lam * n)) / (lam * n)


def restore() -> None:
    lam = .02                                        # failures a month of a stored copy
    for n in (1, 3, 12, 36):
        say(f"test every {n} months", avg=unusable(lam, n), end=1 - math.exp(-lam * n), small=lam * n / 2)
    csv("ch36-r-restore.csv", "month,never,year,quarter", [
        (m, *(100 * (1 - math.exp(-lam * (m % n))) for n in (1000, 12, 3))) for m in np.arange(0, 36.01, .05)])
    say("copies", three=.05 ** 3, shared=.01 + .99 * .05 ** 3, two=.05 ** 2, two_shared=.01 + .99 * .05 ** 2)
    images = {"network devices": (38, .05), "controller programs": (3, .2), "server images": (3, 200.),
              "screen images": (6, 80.)}
    gb = sum(n * g for n, g in images.values())
    say("backup", gb=gb, hours=gb * 8 / .5 / 3600, configs=38 * .05 + .6)


def patches() -> None:
    for w in (30, 90, 365):
        m, x = ot.patch_exposure_days(14, w)
        say(f"window {w}", mean=m, worst=x, with_notice=m + 30, share_waiting=w / 2 / m)
    for n in (14, 30, 90):
        say(f"maker's notice {n}", total=n + 14 + 45)
    say("notices", a_month=2, mean_waiting=2 * 12 / 365 * 59, a_window=2 * 12 / 365 * 90)
    jobs = [("a", 3, 1), ("b", 9, 3), ("c", 6, 1), ("d", 2, 3)]          # severity, reach
    def cost(order):
        t, c = 0, 0
        for _, s, r in order:
            t += 3
            c += s * r * t
        return c
    best = sorted(jobs, key=lambda j: -j[1] * j[2])
    sev = sorted(jobs, key=lambda j: -j[1])
    say("queue", arrival=cost(jobs), severity=cost(sev), product=cost(best),
        brute=min(cost(p) for p in itertools.permutations(jobs)), order="".join(j[0] for j in best))


def change() -> None:
    say("change", hours=60 * 2, drift_quarter=45, drift_week=3.5, drift_day=.5)


def lifetimes() -> None:
    for y in (5, 7, 10, 15):
        g = math.ceil(25 / y)
        say(f"support {y}", generations=g, replacements=g - 1, of_38=38 * (g - 1))


# ---- D: review -----------------------------------------------------------
CABLES = [("turbine ring 1", "core 1"), ("turbine ring 1", "core 2"), ("turbine ring 2", "core 1"),
          ("turbine ring 2", "core 2"), ("PV ring", "core 1"), ("substation", "core 1"), ("substation", "core 2"),
          ("plant controller", "core 1"), ("plant controller", "core 2"),
          ("server 1", "core 1"), ("server 2", "core 2"), ("firewall 1", "core 1"), ("firewall 2", "core 2"),
          ("firewall 1", "grid link"), ("firewall 2", "grid link"), ("firewall 1", "middle"), ("firewall 2", "middle"),
          ("core 1", "core 2")]
SHARED = {"supply panel": ["core 1", "core 2"], "server cabinet": ["server 1", "server 2", "firewall 1", "firewall 2"]}
FIXED = {"supply 1": ["core 1"], "supply 2": ["core 2"], "cabinet 1": ["server 1", "firewall 1"],
         "cabinet 2": ["server 2", "firewall 2"]}
ENDS = ("turbine ring 1", "turbine ring 2", "PV ring", "substation", "middle", "grid link", "servers")


def cut_off(node: str, start: str = "servers", cables=None, shared=None) -> list[str]:
    """What the start can no longer reach when one node, or one shared cabinet or supply, is out."""
    out = {node, *(shared or SHARED).get(node, [])}
    links = [c for c in (cables or CABLES) if not out & set(c)]
    begin = [x for x in (("server 1", "server 2") if start == "servers" else (start,)) if x not in out]
    seen, todo = set(begin), list(begin)
    while todo:
        x = todo.pop()
        for a, b in links:
            for p, q in ((a, b), (b, a)):
                if p == x and q not in seen:
                    seen.add(q)
                    todo.append(q)
    if seen & {"server 1", "server 2"}:
        seen.add("servers")
    return [e for e in ENDS if e not in seen]


def single_points() -> None:
    for start in ("servers", "plant controller"):
        for n in ("core 2", "core 1", "server cabinet", "supply panel"):
            say(f"{start}, without {n}", lost=" + ".join(cut_off(n, start)) or "nothing")
    better = CABLES + [("PV ring", "core 2")]
    lost = [cut_off(n, "plant controller", better, FIXED) for n in ("core 1", "core 2", *FIXED)]
    say("after two supplies, two cabinets and the second cable", lost="nothing" if not any(lost) else lost)


UNIT_LIFE = 50_000.                                       # h between failures of one firewall


def down(repair: float, pair: bool, common: float = .05, cure: float = 72.) -> float:
    """Hours a year without the border: a failed unit is repaired in `repair` hours, a fault of
    settings or firmware shared by both units is cured in `cure` hours."""
    u = repair / (UNIT_LIFE + repair)
    fail = 8760 / UNIT_LIFE
    if not pair:
        return 8760 * u
    return 8760 * u * u + common * fail * cure + .02 * fail * .5


def firewall_pair() -> None:
    say("one unit", from_the_maker_h=down(72, False), spare_and_version_min=60 * down(2.2, False))
    for name, cure in (("no earlier version", 72.), ("earlier version ready", 2.2)):
        cross = (1 - down(72, True, 0, cure)) / (8760 / UNIT_LIFE * cure)
        say(f"pair, {name}", min_at_5=60 * down(72, True, .05, cure), min_at_10=60 * down(72, True, .10, cure),
            h_at_10=down(72, True, .10, cure), share_at_1_h=cross)
    say("pair as promised", minutes=60 * 8760 * (72 / 50_072) ** 2)
    say("pair, parts", fail_a_year=8760 / UNIT_LIFE, common=.05 * 8760 / UNIT_LIFE * 72, switch=.02 * 8760 / UNIT_LIFE * .5,
        both=8760 * (72 / 50_072) ** 2)


def suppliers() -> None:
    s = {"A": (4, 4, 3, 4, 2), "B": (2, 3, 2, 3, 5), "C": (5, 2, 4, 5, 3)}
    keys = ("dev", "support", "notice", "origin", "local")
    w = dict(zip(keys, (3, 3, 2, 2, 1)))
    say("scores", **{k: ot.weighted_score(dict(zip(keys, v)), w) for k, v in s.items()})
    w4 = dict(w, support=5)
    say("scores, support 5", **{k: ot.weighted_score(dict(zip(keys, v)), w4) for k, v in s.items()})
    say("tie", support_weight=((5 - 4) * 3 + (4 - 3) * 2 + (5 - 4) * 2 + (3 - 2)) / (4 - 2))


def wipe() -> None:
    d = dict(switches=30, firewalls=2, rtu=1, servers=2, historian=1, clocks=2, screens=6, controllers=2,
             laptops=3, jump=1)
    say("wipe", n=sum(d.values()))
    say("laptop", contract=5.2)


def main() -> None:
    for f in (money, reach, risks, expected_loss, rule_review, rule_ageing, accounts, remote, secrets, harden,
              logs, alerts, recovery, restore, patches, change, lifetimes, single_points, firewall_pair,
              suppliers, wipe):
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
