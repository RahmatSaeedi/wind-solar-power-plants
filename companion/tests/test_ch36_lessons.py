"""Chapter 36 (rewrite): second-route checks and the numbers printed in the text."""
from __future__ import annotations

import itertools
import math
import shutil

import numpy as np
import pytest

from companion.ch36 import exercises as ex
from companion.ch36 import lessons as ls
from companion.ch36.common import DATA, EXPECTED


def out(name: str) -> dict[str, dict[str, float]]:
    text = (EXPECTED / name).read_text(encoding="utf-8")
    assert text.strip()
    d: dict[str, dict[str, float]] = {}
    for line in text.splitlines():
        key, _, rest = line.partition(": ")
        d[key] = {}
        for part in rest.split(", "):
            k, eq, v = part.partition("=")
            if eq:
                try:
                    d[key][k] = float(v)
                except ValueError:
                    d[key][k] = v
    return d


@pytest.fixture(scope="module")
def r():
    return out("lessons.txt")


@pytest.fixture(scope="module")
def e():
    return out("exercises.txt")


def above(x, limit):
    """Energy above a limit by the duration curve: hours above each level, added over the levels."""
    levels = np.arange(limit, x.max() + .01, .01) + .005
    ordered = np.sort(x)
    return (len(x) - np.searchsorted(ordered, levels)).sum() * .01


def test_separate_limits_by_duration_curves(r):
    net = ls.hourly()
    assert net.sum() / 1e3 == pytest.approx(295.14, abs=.01)
    wind, sun, outage = ls.parts()
    units = (above(wind, 27.3) + above(sun, 22.7)) / 8760
    assert units == pytest.approx(r["loss an hour"]["at_units"], rel=2e-3)
    assert above(net, 50) / 8760 == pytest.approx(r["loss an hour"]["pooled"], rel=2e-3)
    # losses between the units and the grid take 1 to 4 % of the marginal energy
    assert .96 < r["loss an hour"]["at_grid"] / units < .99
    assert units > 2.5 * r["loss an hour"]["pooled"]                  # the tempting answer is far too low
    assert ls.at_the_grid(wind, sun, outage) == pytest.approx(net, abs=1e-3)


def test_worst_five_days_by_sliding(r):
    net = ls.hourly()
    wind, sun, outage = ls.parts()
    lost = ls.at_the_grid(wind, sun, outage) - ls.at_the_grid(np.minimum(wind, 27.3), np.minimum(sun, 22.7), outage)
    for x, key in ((net, "5 days stopped"), (lost, "5 days at local limits")):
        w = np.convolve(x, np.ones(120), "valid")
        assert w.max() * 70 == pytest.approx(r[key]["worst_u"], rel=1e-4)
        assert w.mean() * 70 == pytest.approx(r[key]["u"], rel=1e-4)


NEEDED = {  # what the plant must do over the network, written without looking at the table
    "cap from the grid centre": ("grid centre", "control", "telecontrol"),
    "see turbines": ("control", "turbines", "read"), "see inverters": ("control", "inverters", "read"),
    "see and switch the substation": ("control", "substation", "telecontrol"),
    "limit wind": ("control", "turbines", "command"), "limit sun": ("control", "inverters", "command"),
    "one clock": ("control", "all field", "time"), "one clock in the middle zone": ("control", "middle", "time"),
    "change and copy settings": ("control", "all field", "settings"),
    "collect logs": ("all field", "control", "log"), "logs of the middle zone": ("middle", "control", "log"),
    "named accounts": ("all field", "control", "login"), "accounts of the middle zone": ("middle", "control", "login"),
    "fire news": ("fire panel", "control", "news"), "copy of the data": ("control", "middle", "copy"),
    "reports": ("office", "middle", "copy-read"), "checked files in": ("control", "middle", "fetch"),
    "files from the office": ("office", "middle", "file-in"), "files from the maker": ("vendor", "middle", "file-in"),
    "maker's visit": ("vendor", "middle", "session"), "maker's visit, second leg": ("middle", "control", "session"),
    "warranty data for the maker": ("vendor", "middle", "copy-read"),
    "forecast": ("middle", "weather service", "forecast")}


def test_each_needed_function_has_a_row_and_each_row_a_need():
    assert set(NEEDED.values()) == {t[:3] for t in ls.TALKS}
    assert not any(a in ("office", "vendor") and b not in ("middle",) for a, b, *_ in ls.TALKS)


def test_each_remedy_has_a_conversation():
    """A finding that takes a way off must leave the need behind it a permitted way."""
    rows = {t[:3] for t in ls.TALKS}
    for closed, legs in {("inverters", "maker cloud"): [("control", "middle", "copy"), ("vendor", "middle", "copy-read")],
                         ("office", "control"): [("control", "middle", "copy"), ("office", "middle", "copy-read")]}.items():
        assert not any(t[:2] == closed for t in ls.TALKS)
        assert all(x in rows for x in legs)


def test_conversations_and_rules(r):
    z = r["zones"]
    assert (z["rows"], z["core"], z["crossing"], z["conduits"], z["no_login"]) == (23, 9, 13, 9, 11)
    assert z["ot_devices"] == 86
    total = sum(k for *_, k in ls.SEEN)
    assert sum(ls.hits(ls.RULES).values()) == total
    wanted = {t[:3] for t in ls.TALKS if t[3] == "border"}
    not_wanted = sum(k for a, b, s, k in ls.SEEN if (a, b, s) not in wanted)      # by set, not by rule
    assert not_wanted == r["after"]["r9"] == 100_814
    assert r["hits"]["r9"] == 0 and r["hits"]["r6"] == not_wanted + 3
    assert r["open ways before"]["n"] == 6 * 5 * 12 and r["open ways cleaned"]["n"] == 6
    assert r["open ways cleaned"]["missing"] == 13 - 6 and r["open ways complete"]["missing"] == 0


def test_order_of_two_allow_rules_does_not_matter_after_cleaning():
    good = [x for x in ls.RULES if x["id"] not in "67"]
    ref = {s[:3]: ls.first_match(good, *s[:3])["action"] for s in ls.SEEN}
    for p in itertools.islice(itertools.permutations(good[:-1]), 200):
        assert {s[:3]: ls.first_match([*p, good[-1]], *s[:3])["action"] for s in ls.SEEN} == ref


def test_ageing_closed_form(r):
    live = 4 * (1 - .97 ** 60) / .03
    assert r["rules never"]["live"] == pytest.approx(live, rel=1e-5)
    assert r["rules never"]["dead"] == pytest.approx(240 - live, rel=1e-5)


def test_recovery_by_all_paths(r):
    def longest(k):
        h, need = ls.STEPS[k]
        return h + max((longest(n) for n in need), default=0)
    for k in ls.STEPS:
        assert longest(k) == pytest.approx(r["ready"][k])
    assert r["ready"]["serial"] == pytest.approx(35.9)
    assert r["ready"]["screens"] == pytest.approx(1 + 2 + 6.2 + 2)
    assert r["options"]["all"] == pytest.approx(1 + 2 + 3.2) and r["options"]["all"] < 8 < r["ready"]["screens"]
    for k in ("firewall", "screens_early", "server_image"):
        assert r["options"][k] > 8                                   # no single change is enough


def test_recovery_with_one_person(r):
    crew = [2.2, 1, 2, 6.2, 2]
    assert r["one person, first plan"]["screens"] == pytest.approx(sum(crew[1:]))
    assert r["one person, first plan"]["firewall_first"] == pytest.approx(sum(crew))
    assert r["one person, three changes"]["screens"] == pytest.approx(1 + 2 + 3.2 + 2)
    assert min(r["one person, three changes"].values()) > 8 > r["two people, three changes"]["end"]


def test_restore_by_draws(r):
    rng = np.random.default_rng(36)
    age = rng.uniform(0, 12, 400_000)
    broken = rng.exponential(1 / .02, 400_000) < age
    assert broken.mean() == pytest.approx(r["test every 12 months"]["avg"], abs=.002)


def test_alerts_by_draws(r):
    rng = np.random.default_rng(7)
    false = rng.binomial(1_200_000 - 25, .001, 400).mean()
    assert false == pytest.approx(r["alerts"]["false"], rel=.01)
    assert r["alerts"]["right"] == pytest.approx(24 / 1224, rel=1e-3)


def test_wait_for_a_window_by_draws(r):
    rng = np.random.default_rng(3)
    ready_day = rng.uniform(0, 90, 200_000) + 14                  # finished tests fall anywhere
    wait = 14 + (90 - ready_day % 90)
    assert wait.mean() == pytest.approx(r["window 90"]["mean"], abs=.3)


def test_single_points_by_matrix():
    links = ls.CABLES + [("servers", "server 1"), ("servers", "server 2")]
    names = sorted({n for c in links for n in c})
    for start in ("servers", "plant controller"):
        for gone in ("core 1", "core 2", "server cabinet", "supply panel"):
            out = {gone, *ls.SHARED.get(gone, [])}
            keep = [n for n in names if n not in out]
            m = np.eye(len(keep), dtype=int)
            for a, b in links:
                if not out & {a, b}:
                    i, j = keep.index(a), keep.index(b)
                    m[i, j] = m[j, i] = 1
            far = np.linalg.matrix_power(m, len(keep))[keep.index(start)]
            seen = {n for n, v in zip(keep, far) if v}
            if start == "servers" and gone == "server cabinet":
                seen = set()                                         # both servers are off: nobody looks
            if not seen & {"server 1", "server 2"}:
                seen.discard("servers")
            assert set(ls.cut_off(gone, start)) == set(ls.ENDS) - seen, (start, gone)


def test_firewall_pair_by_draws(r):
    """Single faults in 200,000 synthetic years, each one independent, shared or badly switched."""
    rng = np.random.default_rng(11)
    years = 200_000
    n = rng.poisson(years * 8760 / 50_000)
    shared, switch = rng.random(n) < .05, rng.random(n) < .02
    for cure, key in ((72., "pair, no earlier version"), (2.2, "pair, earlier version ready")):
        minutes = 60 * (shared.sum() * cure + switch.sum() * .5) / years + 60 * 8760 * (72 / 50_072) ** 2
        assert minutes == pytest.approx(r[key]["min_at_5"], rel=.04)
    assert ls.down(72, True, r["pair, no earlier version"]["share_at_1_h"]) == pytest.approx(1, abs=1e-4)
    assert r["pair, earlier version ready"]["share_at_1_h"] > 1       # never crosses one hour


def test_bits_by_counting():
    assert 26 ** 8 == round(2 ** 37.6035, -9) or abs(math.log2(26 ** 8) - 37.6035) < 1e-3
    assert math.log2(62 ** 12) == pytest.approx(71.45, abs=.01)


def test_rare_event(r):
    assert math.exp(-5 * r["rare"]["upper_after_5_quiet"]) == pytest.approx(.05, rel=1e-4)
    quiet = (np.random.default_rng(5).random((200_000, 5 * 12)) < .05 / 12).sum(axis=1) == 0      # month by month
    assert quiet.mean() == pytest.approx(r["rare"]["none_in_5_at_005"], abs=.005)


def test_exercises_and_sheet(e):
    assert e["sheet chain"]["serial"] == pytest.approx(8.5) and e["sheet chain"]["parallel"] == pytest.approx(6.5)
    assert e["example 1"]["screens"] == 8 and e["example 1 faster server"]["screens"] == 6
    assert e["ex queue"]["cost"] == e["ex queue"]["brute"]


def test_outputs_are_current(monkeypatch, tmp_path):
    """Run both programs into an empty folder and compare; the files of the book are not written."""
    for name in ("net_hourly.csv", "parts_hourly.csv"):
        shutil.copy(EXPECTED / name, tmp_path / name)
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(ls, "EXPECTED", tmp_path)
    monkeypatch.setattr(ls, "DATA", data)
    monkeypatch.setattr(ex, "EXPECTED", tmp_path)
    monkeypatch.setattr(ls, "OUT", [])
    ls.main()
    ex.main()
    for name in ("lessons.txt", "exercises.txt"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (EXPECTED / name).read_text(encoding="utf-8")
    for f in data.iterdir():
        assert f.read_bytes() == (DATA / f.name).read_bytes(), f.name


def test_module_names():
    assert ex.main and ls.main


def test_numbers_printed_in_the_chapter(r, e):
    """The digits in the text are the rounded values of the outputs."""
    root = EXPECTED.parents[2] / "chapters" / "36"
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("_36-*.qmd")))
    printed = {
        f"{r['5 days stopped']['worst_u'] / 1e3:.0f} k u": 1,
        f"{r['5 days at local limits']['u'] / 1e3:.0f}": 1, f"{r['5 days at local limits']['worst_u'] / 1e3:.0f} k u": 1,
        f"{r['loss an hour']['at_units']:.1f}": 1, f"{r['loss an hour']['at_grid']:.1f}": 3,
        f"{r['after']['r9']:.0f}": 3, f"{r['hits']['r6']:.0f}": 2,
        f"{r['ready']['screens']:.1f}": 4, f"{r['options']['all']:.1f}": 4, f"{r['ready']['historian']:.1f}": 1,
        f"{r['one person, three changes']['screens']:.1f}": 1, f"{r['one person, three changes']['firewall_first']:.1f}": 1,
        f"{100 * r['test every 12 months']['avg']:.1f}": 2, f"{100 * r['test every 36 months']['avg']:.1f}": 1,
        f"{r['log firewalls']['gb']:.1f}": 1, f"{r['log servers']['gb']:.1f}": 1,
        f"{r['secret 12 letters and digits']['bits']:.1f}": 1, f"{r['deny watch']['limit']:.1f}": 2,
        f"{r['remote']['forgotten_h']:.0f}": 1, f"{r['remote']['with_timeout']:.1f}": 1,
        f"{r['queue']['arrival']:.0f}": 1, f"{r['scores']['C']:.2f}": 1, f"{r['scores, support 5']['A']:.2f}": 1,
        f"{r['one unit']['from_the_maker_h']:.1f}": 2, f"{r['pair, earlier version ready']['min_at_5']:.1f} min": 1,
        f"{r['pair, earlier version ready']['min_at_10']:.1f}": 2, f"{100 * r['pair, no earlier version']['share_at_1_h']:.1f}": 1,
        f"{e['ex pair 10 %']['hours']:.2f}": 1, f"{e['sheet chain']['serial']:.1f}": 1, f"{e['sheet chain']['parallel']:.1f}": 1,
    }
    for value, least in printed.items():
        assert text.count(value) >= least, value
    assert r["pair, no earlier version"]["min_at_5"] == pytest.approx(39, abs=.5)
    assert r["one unit"]["spare_and_version_min"] == pytest.approx(23, abs=.5)
