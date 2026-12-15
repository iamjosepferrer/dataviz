"""
Since 2010, young Lithuanians leave home 4 years earlier and young Greeks 2.6 years later, while the EU average barely moved.

Follow-up to age-leaving-home: a slope chart of the estimated average age at which young people leave the
parental household in 2010 (the first year with all 27 EU countries), 2017 (the midpoint) and 2025 (the latest).
The EU average barely moved: in most eastern countries young people now leave earlier, in Greece and Spain later.
4:5 (1080 x 1350) for LinkedIn and X.

    data.csv    average age, women and men together, by country and year, 2010 to 2025 (Eurostat snapshot)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as c  # noqa: E402

YEARS = (2010, 2017, 2025)  # first year with every EU country, midpoint, latest
HEIGHT = 1350
NAMES = c.EU | {"EU27_2020": "EU average"}
EARLIER, LATER = ["LT"], ["EL", "ES"]
SHORT = {"EU27_2020": "EU"}
EAST = ["BG", "CZ", "EE", "HR", "HU", "LT", "LV", "PL", "RO", "SI", "SK"]


def download():
    d = c.eurostat("yth_demo_030", sex="T", geo=list(NAMES), time=list(range(YEARS[0], YEARS[-1] + 1)))
    out = d.pivot(index="geo", columns="time", values="value").reset_index().melt(
        id_vars="geo", var_name="year", value_name="age")
    out.insert(1, "country", out.geo.map(NAMES))
    return out.sort_values(["geo", "year"])


def run(args):
    # jf-dataviz-style tokens at 1.5x, as in age-leaving-home
    c.C.update(card="#EBE3D4", muted="#5E6170", grid="#DAD0BF")
    d = c.snapshot(HERE / "data.csv", download, args.refresh).pivot(index="geo", columns="year", values="age")
    first, mid, last = YEARS
    change = (d[last] - d[first]).drop("EU27_2020")
    before_break = d[2020] - d[first]
    c.check_claims({
        "All 27 EU countries and the EU average in every year shown": d[list(YEARS)].notna().all().all() and len(d) == 28,
        "Young Lithuanians now leave home 4 years earlier than in 2010": round(d.loc["LT", first] - d.loc["LT", last]) == 4,
        "Lithuania has the biggest drop": change.idxmin() == "LT",
        "Young Greeks leave home 2.6 years later than in 2010": round(d.loc["EL", last] - d.loc["EL", first], 1) == 2.6,
        "The EU average barely moved (26.5 to 26.3)": (round(d.loc["EU27_2020", first], 1), round(d.loc["EU27_2020", last], 1)) == (26.5, 26.3),
        "In most eastern countries young people now leave earlier": (change[EAST] < 0).sum() > len(EAST) / 2,
        "in Greece and Spain later": (change[LATER] > 0).all(),
        "Rises and falls cancel out (EU average within 0.5 years)": abs(d.loc["EU27_2020", last] - d.loc["EU27_2020", first]) < 0.5,
        "Greece 2010 to 2025: 28.3 to 30.9, Spain 28.4 to 30.2": [round(d.loc[k, y], 1) for k in LATER for y in (first, last)] == [28.3, 30.9, 28.4, 30.2],
        "Lithuania 26.8 to 22.7": (round(d.loc["LT", first], 1), round(d.loc["LT", last], 1)) == (26.8, 22.7),
        "Lithuania was already falling, and Greece and Spain rising, before 2021": before_break["LT"] < 0 and (before_break[LATER] > 0).all(),
    })

    svg, top = c.header(["Since 2010, young Lithuanians leave home",
                         "4 years earlier and young Greeks 2.6 years later,",
                         "while the EU average barely moved"],
                        "Average age at leaving the parental home, 2010 to 2025. In most eastern countries young "
                        "people now leave earlier, in Greece and Spain later.",
                        size=42, dek_size=25, byline_size=21)
    foot, ftop = c.footer([
        ("Method:", "Labour Force Survey estimate. Eurostat flags a break in 2021 for every country, when the survey "
                    "changed method. Lithuania was already falling, and Greece and Spain rising, before 2021."),
        ("Source:", "Eurostat (yth_demo_030), women and men together."),
    ], HEIGHT, size=21)

    PL, PR = 190, 830  # wide: names only at the 2025 end, values alone at 2010
    PT, PB = top + 92, ftop - 48
    y0, y1 = 20, 32
    sx = lambda yr: PL + (yr - first) / (last - first) * (PR - PL)
    sy = lambda v: PB - (v - y0) / (y1 - y0) * (PB - PT)

    for yr in YEARS:
        svg.append(c.line(sx(yr), PT - 14, sx(yr), PB, c.C["grid"], 1.5))
        svg.append(c.text(sx(yr), PT - 30, yr, 24, 800, c.C["ink"], "middle"))
    for v in range(20, 33, 2):
        svg.append(c.text(c.X0, sy(v) + 8, v, 22, 400, c.C["ink2"]))  # flush with the title, dek and footer
    svg.append(c.text(c.X0, PT - 30, "Age", 22, 700, c.C["ink2"]))  # the unit, once, on the same left edge

    def path(k, colour, w):
        return c.polyline([(sx(yr), sy(d.loc[k, yr])) for yr in YEARS], colour, w)

    focus = EARLIER + LATER + ["EU27_2020"]
    for k in d.index:
        if k not in focus:
            svg.append(path(k, c.C["ctxl"], 3))
    colour_of = {"EU27_2020": c.C["ink"], "EL": c.C["apricot"], "ES": c.C["sage"], "LT": c.C["blue"]}
    for k in ["EU27_2020"] + LATER + EARLIER:
        colour = colour_of[k]
        svg.append(path(k, colour, 5))
        for yr in YEARS:
            svg.append(c.dot(sx(yr), sy(d.loc[k, yr]), 8, colour, ring=3))

    # labels: the value alone at 2010, name and value at 2025; colour ties the two ends together
    def place(keys, year, gap=30):
        ys = {k: sy(d.loc[k, year]) for k in keys}
        order = sorted(keys, key=ys.get)
        for a, b in zip(order, order[1:]):
            if ys[b] - ys[a] < gap:
                shift = (gap - (ys[b] - ys[a])) / 2
                ys[a] -= shift
                ys[b] += shift
        return ys
    left, right = place(focus, first, 28), place(focus, last, 28)
    for k in focus:
        ink = c.text_shade(colour_of[k])
        svg.append(c.text(sx(first) - 18, left[k] + 8, f"{d.loc[k, first]:.1f}", 22, 700, ink, "end"))
        svg.append(c.text(sx(last) + 18, right[k] + 8, f"{SHORT.get(k, NAMES[k])} {d.loc[k, last]:.1f}", 22, 700, ink))

    # the one note, under the EU label: rises and falls cancel out in the EU average
    ey = sy(d.loc["EU27_2020", last])
    nx, ny = sx(last) + 20, ey + 76
    svg.append(c.note(["Rises and falls", "cancel out"], nx, ny, step=27, size=22))
    svg.append(c.arrow((nx - 8, ny - 8), (sx(2022.4), ny - 4), (sx(2021.6), ey + 14)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "leaving-home-since-2010.png", run)
