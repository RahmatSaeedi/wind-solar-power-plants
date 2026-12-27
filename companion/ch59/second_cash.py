"""Chapter 59: a second, short cash flow of the verdict case.

Written apart from chapter 21's model: it imports nothing from it, uses no
arrays and types its inputs again from the tables of chapters 21, 22 and 59.
It checks the arithmetic of the verdict, not the prices behind it.

    python -m companion.ch59.second_cash
"""
CAPEX = 142_800.0                  # k u, no battery, contingency inside
OPEX = 4_110.0                     # k u a year, money of year 1
LATE, GAP = 12 * 174 / 30.4 / 12 + 15 - 18, 783.0     # months late; k u of cash a month


# [start: second]
def owner_return(energy: float, building: float, running: float, price: float, late: float = LATE) -> float:
    """Owner's return, per cent. energy: GWh of year 1; building and running: k u."""
    cash = {"P50": [], "P90": []}
    for case, share in (("P50", 1.0), ("P90", 276.0 / 295.14)):
        for y in range(1, 26):
            grow = 1.025 ** (y - 1)
            sun = 0.962 * 108.36 * (1 - (1 - .005 * y) / .995)          # panels lose 0.5 % a year
            gwh = energy * share * (1 - sun / 295.14) * .99            # 1 % curtailed unpaid
            u = price * 1.02 ** (y - 1) if y <= 20 else 45.0 * grow
            repair = {12: 1_500.0, 15: 1_800.0}.get(y, 0.0) * grow
            cash[case].append((gwh * u, running * grow, repair))
    # the loan: 15 years at 6 %, the smallest of three limits
    after = {c: [.93 * (a - b - r) for a, b, r in rows[:15]] for c, rows in cash.items()}
    worth = {c: sum(x / 1.06 ** (k + 1) for k, x in enumerate(v)) for c, v in after.items()}
    limits = [(.75 * 1.06 * building, "P50"), (worth["P50"] / 1.30, "P50"), (worth["P90"] / 1.20, "P90")]
    loan, shape = min(limits)
    pay = [x * loan / worth[shape] for x in after[shape]] + [0.0] * 10
    # building: 40 and 60 per cent; interest while building; fee; half a year of payments kept
    share = loan / (1.06 * building)
    idc = .06 * share * building * (.2 + .7)
    book = building + idc + .015 * loan
    own = book + pay[0] / 2 - loan
    flow = [(0.0, -.4 * own), (1.0, -.6 * own), (1 + late / 12, -GAP * late)]
    owed, loss, wc = loan, 0.0, 0.0
    for y in range(1, 26):
        income, cost, repair = cash["P50"][y - 1]
        interest = .06 * owed
        base = income - cost - repair - interest - (book / 20 if y <= 20 else 0.0) - loss
        tax, loss = (.25 * base, 0.0) if base > 0 else (0.0, -base)
        tied = 0.0 if y == 25 else (45 * income - 30 * cost) / 365
        x = income - cost - repair - tax - (tied - wc) - pay[y - 1]
        x += pay[0] / 2 if y == 15 else 0.0
        x -= 2_500.0 * 1.025 ** 24 if y == 25 else 0.0
        wc, owed = tied, owed + interest - pay[y - 1]
        flow.append((y + 1 + late / 12, x))
    assert abs(owed) < 1e-3
    lo, hi = -.05, .5
    for _ in range(60):
        r = (lo + hi) / 2
        lo, hi = (r, hi) if sum(x / (1 + r) ** t for t, x in flow) > 0 else (lo, r)
    return 100 * lo
# [end: second]


def least(energy: float, building: float, running: float) -> float:
    lo, hi = 55.0, 95.0
    for _ in range(40):
        p = (lo + hi) / 2
        lo, hi = (lo, p) if owner_return(energy, building, running, p) > 10 else (p, hi)
    return lo


# energy, building, running cost of the three rows of the verdict table
ONCE = 1_040 + 560 + 1_576
ROWS = {"verdict middle": (295.14 - 8.653, CAPEX + ONCE, OPEX + 270 + 4 * 16.38 - 140),
        "verdict cost at P80": (295.14 - 8.653, CAPEX * (158_443 / 156_450) + ONCE, OPEX + 270 + 4 * 16.38 - 140),
        "verdict severe": (279.795, CAPEX + ONCE, OPEX + 270 + 4 * 16.38 - 140)}

if __name__ == "__main__":
    for name, row in ROWS.items():
        print(f"{name}: {owner_return(*row, 70.0):.2f} %, least price {least(*row):.2f} u/MWh")
