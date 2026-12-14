"""
Greeks work 48% more hours than Germans and produce 56% less per hour.

Scatter of the 27 EU countries in 2025: hours worked per person employed against GDP per hour worked,
in purchasing power standards. Square (1080 x 1080) for LinkedIn and X.

    data.csv    hours worked, people employed and GDP in PPS by country (Eurostat snapshot)
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as c  # noqa: E402

YEAR = 2025
HEIGHT = 1080


def download():
    e = c.eurostat("nama_10_a10_e", unit=["THS_HW", "THS_PER"], nace_r2="TOTAL", na_item="EMP_DC",
                   geo=list(c.EU), time=YEAR)
    g = c.eurostat("nama_10_gdp", unit="CP_MPPS_EU27_2020", na_item="B1GQ", geo=list(c.EU), time=YEAR)
    out = e.pivot(index="geo", columns="unit", values="value").rename(
        columns={"THS_HW": "hours_worked_thousands", "THS_PER": "persons_employed_thousands"})
    out["gdp_pps_millions"] = g.set_index("geo").value
    out.insert(0, "country", out.index.map(c.EU))
    out.insert(1, "year", YEAR)
    return out.reset_index()


def run(args):
    d = c.snapshot(HERE / "data.csv", download, args.refresh).set_index("geo")
    d["hours"] = d.hours_worked_thousands / d.persons_employed_thousands
    d["gdp_ph"] = d.gdp_pps_millions * 1e3 / d.hours_worked_thousands
    el, de, ie = d.loc["EL"], d.loc["DE"], d.loc["IE"]
    more, less = el.hours / de.hours - 1, 1 - el.gdp_ph / de.gdp_ph
    c.check_claims({
        "All 27 EU countries have data": len(d.dropna()) == 27,
        "Greeks work 48% more hours than Germans": round(more * 100) == 48,
        "and produce 56% less per hour": round(less * 100) == 56,
        "Germany works the fewest hours, Poland the most": d.hours.idxmin() == "DE" and d.hours.idxmax() == "PL",
        "Ireland is off the scale (above 100)": ie.gdp_ph > 100 and d.drop("IE").gdp_ph.max() < 100,
    })

    svg, top = c.header(["Greeks work 48% more hours than Germans", "and produce 56% less per hour"],
                        f"Each dot is an EU country in {YEAR}. The longer people work, the less each hour produces.")
    foot, ftop = c.footer([
        ("Method:", "hours worked divided by people employed, so more part-time work means fewer hours. GDP per hour in PPS."),
        ("Source:", f"Eurostat national accounts (nama_10_a10_e, nama_10_gdp), {YEAR}, provisional."),
    ], HEIGHT)

    PT, PB, PL, PR = top + 62, ftop - 80, 104, c.X1
    x0, x1, y0, y1 = 1300, 2040, 20, 100
    sx = lambda v: PL + (v - x0) / (x1 - x0) * (PR - PL)
    sy = lambda v: PB - (v - y0) / (y1 - y0) * (PB - PT)

    svg.append(c.text(c.flush("G", 17, 700), top + 30, "GDP per hour worked, in PPS (about euros at equal prices)", 17, 700))
    for v in range(20, 101, 20):
        svg.append(c.line(PL, sy(v), PR, sy(v), c.C["ctxl"]))
        svg.append(c.text(PL - 12, sy(v) + 5, v, 15, 400, c.C["ink2"], "end"))
    svg.append(c.line(PL, PB, PR, PB, c.C["ink"], 1.2))
    for v in range(1400, 2001, 200):
        svg.append(c.text(sx(v), PB + 26, f"{v:,}", 15, 400, c.C["ink2"], "middle"))
    svg.append(c.text(PR, PB + 54, "Hours worked per person employed, per year", 17, 700, c.C["ink"], "end"))

    # grey countries, a few of them named (dx, dy, anchor)
    named = {"LU": (12, 5, "start"), "DK": (-12, 5, "end"), "NL": (12, -8, "start"), "BE": (12, 5, "start"),
             "FR": (0, 30, "middle"), "IT": (12, -8, "start"), "ES": (12, 5, "start"), "PL": (12, 5, "start"),
             "BG": (-12, 5, "end"), "AT": (0, -14, "middle")}
    for k, r in d.sort_values("gdp_ph").iterrows():
        if k in ("EL", "DE", "IE"):
            continue
        svg.append(c.dot(sx(r.hours), sy(r.gdp_ph), 7, c.C["ctx"]))
        if k in named:
            dx, dy, anchor = named[k]
            svg.append(c.text(sx(r.hours) + dx, sy(r.gdp_ph) + dy, c.EU[k], 15, 400, c.C["ink2"], anchor))

    # the two countries in the headline
    x, y = sx(de.hours), sy(de.gdp_ph)
    svg.append(c.dot(x, y, 9.5, c.C["apricot"]))
    svg.append(c.text(x - 8, y + 32, "Germany", 22, 800, c.C["apricot"]))
    svg.append(c.text(x - 8, y + 54, f"{de.hours:,.0f} hours a year", 16))
    svg.append(c.text(x - 8, y + 74, f"€{de.gdp_ph:.0f} an hour", 16))
    x, y = sx(el.hours), sy(el.gdp_ph)
    svg.append(c.dot(x, y, 9.5, c.C["blue"]))
    svg.append(c.text(x - 20, y + 2, "Greece", 22, 800, c.C["blue"], "end"))
    svg.append(c.text(x - 20, y + 24, f"{el.hours:,.0f} hours, €{el.gdp_ph:.0f} an hour", 16, anchor="end"))

    # Ireland sits above the axis, marked with a triangle and the note
    ix, iy = sx(ie.hours), sy(y1)
    svg.append(f'<path d="M{ix - 9:.1f} {iy + 4:.1f} L{ix:.1f} {iy - 11:.1f} L{ix + 9:.1f} {iy + 4:.1f} Z" fill="{c.C["ctx"]}"/>')
    svg.append(c.text(ix + 16, iy + 2, f"Ireland, €{ie.gdp_ph:.0f}", 15, 400, c.C["ink2"]))
    nx, ny = ix + 150, iy + 62
    svg.append(c.note(["Off the scale: Ireland's GDP is", "pumped up by multinationals' profits"], nx, ny))
    svg.append(c.arrow((nx - 6, ny - 14), (nx - 30, iy + 6), (ix + 112, iy - 2)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "hours-vs-output.png", run)
