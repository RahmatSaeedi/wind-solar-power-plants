"""Chapter 5 (rewrite 2026-12): the short functions printed in groups E and F.

Every listing of the chapter is one function of this file, so what the
reader sees is what the tests run (companion/tests/test_ch05_snippets.py).
"""
from __future__ import annotations

import csv


def turbine_state(v_ms):
    if v_ms < 3:
        return "off"
    elif v_ms < 13:
        return "on the curve"
    elif v_ms <= 25:
        return "rated"
    else:
        return "off"


def day_energy(powers_mw, step_h):
    energy_mwh = 0.0
    for power_mw in powers_mw:
        energy_mwh = energy_mwh + power_mw * step_h
    return energy_mwh


def capacity_factor(energy_mwh, rated_mw, hours=8760):
    """Energy over the energy at rated power (0 to 1)."""
    if rated_mw <= 0 or hours <= 0:
        raise ValueError("rated power and hours must be positive")
    if energy_mwh < 0:
        raise ValueError("energy cannot be negative")
    return energy_mwh / (rated_mw * hours)


def count_flags(rows):
    count = {}
    for row in rows:
        flag = row["flag"]
        count[flag] = count.get(flag, 0) + 1
    return count


def read_speeds(path, low=0.0, high=75.0):
    good, bad = [], []
    with open(path, encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            try:
                hour, text = row
                speed = float(text)
            except ValueError:
                bad.append((reader.line_num, row))
                continue
            if low <= speed <= high:
                good.append(speed)
            else:
                bad.append((reader.line_num, row))
    return good, bad


def f(a, b):
    return a * b * 0.85 * 0.98 / 1000


def pv_energy_gwh(peak_mwp, ghi_kwh_m2, pr_dc=0.85, eta_inverter=0.98):
    """Annual PV energy from the irradiation, chapter 1 model."""
    energy_mwh = peak_mwp * ghi_kwh_m2 * pr_dc * eta_inverter
    return energy_mwh / 1000


def mean_day(table, column):
    by_hour = table.groupby(table.index.hour)
    return by_hour[column].mean()


def test_known_answers():
    assert capacity_factor(0, 5) == 0
    assert capacity_factor(5 * 8760, 5) == 1
    assert capacity_factor(60, 5, hours=24) == 0.5


def check_balance(generation, export, curtailed, tol_mw=1e-6):
    assert len(generation) == len(export) == len(curtailed)
    for g, e, c in zip(generation, export, curtailed):
        assert c >= 0
        assert e <= 100
        assert abs(g - e - c) < tol_mw


def limit_export(generation, limit_mw):
    export = [min(g, limit_mw) for g in generation]
    curtailed = [g - e for g, e in zip(generation, export)]
    return export, curtailed


def annual_capacity_factor(df, rated_mw):
    hours = 8784
    df["hour"] = df.index.hour
    return df["p_mw"].mean() * hours / (rated_mw * hours)
