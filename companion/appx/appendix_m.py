"""Appendix M: the finance forms for Plant P without the battery.

Chapter 21 prints the year-by-year tables for the design with the battery.
The project decision (D-026) is to build without it, so the filled forms of
Appendix M need the same lines for that case.  They come from the chapter's
own model; nothing is typed here.

    python -m companion.appx.appendix_m
"""
from companion.appx.common import emit
from companion.ch21 import model


def base() -> dict:
    """The chapter 21 model without the battery, base case."""
    return model.run(battery=False)


def sheet() -> list[str]:
    r = base()
    out = ["Plant P without the battery, thousand units, nominal money", ""]
    out.append("uses and sources")
    for name, key in (("capital cost", "capex"), ("interest, construction",
                      "idc"), ("loan fee", "fee"), ("reserve account",
                      "dsra"), ("sum of uses", "uses"), ("loan", "debt"),
                      ("equity", "equity")):
        out.append(f"  {name:24s}{r[key]:12,.0f}")
    out.append(f"  loan share of uses {100 * r['gearing']:.1f} %, limited by"
               f" {r['binding']}")
    out += ["", "year 1"]
    for name, key in (("revenue", "revenue"), ("operating cost", "opex"),
                      ("tax", "tax"), ("working capital", "dwc"),
                      ("cash for debt service", "cfads"),
                      ("interest", "interest"), ("principal", "principal"),
                      ("debt service", "ds")):
        out.append(f"  {name:24s}{r[key][0]:12,.0f}")
    out.append(f"  cover ratio {r['dscr'][0]:.2f}; smallest"
               f" {r['min_dscr']:.2f}, mean {r['avg_dscr']:.2f};"
               f" loan life {r['llcr'][0]:.2f}, smallest"
               f" {r['min_llcr']:.2f}")
    out.append(f"  equity IRR {100 * r['equity_irr']:.2f} %, project IRR"
               f" {100 * r['project_irr']:.2f} %, NPV {r['npv']:,.0f}")
    return out


if __name__ == "__main__":
    emit("appm_sheet", sheet())
