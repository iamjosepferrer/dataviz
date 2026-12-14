"""
Young Croatians leave their parents' home 10 years later than young Finns.

Dumbbell chart of the estimated average age at which young people leave the parental household,
women and men, for the 27 EU countries and the EU average in 2025. 4:5 (1080 x 1350) for LinkedIn and X.

    data.csv    average age by country and sex (Eurostat snapshot)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as c  # noqa: E402

YEAR = 2025
HEIGHT = 1350
NAMES = c.EU | {"EU27_2020": "EU average"}


def download():
    y = c.eurostat("yth_demo_030", sex=["F", "M", "T"], geo=list(NAMES), time=YEAR)
    out = y.pivot(index="geo", columns="sex", values="value").rename(columns={"F": "women", "M": "men", "T": "both"})
    out.insert(0, "country", out.index.map(NAMES))
    out.insert(1, "year", YEAR)
    return out.reset_index()


def run(args):
    d = c.snapshot(HERE / "data.csv", download, args.refresh).set_index("geo").sort_values(["both", "men"])
    c.check_claims({
        "27 EU countries and the EU average": len(d.dropna()) == 28,
        "Croatians leave latest, Finns earliest": d.drop("EU27_2020").both.idxmax() == "HR" and d.both.idxmin() == "FI",
        "10 years later": 10 <= d.loc["HR", "both"] - d.loc["FI", "both"] < 10.5,
        "Malta is the only country where young women move out later": list(d.index[d.women > d.men]) == ["MT"],
    })

    svg, top = c.header(["Young Croatians leave their parents' home", "10 years later than young Finns"],
                        f"Estimated average age at which young people move out of their parents' home, {YEAR}. "
                        "Young men stay longer almost everywhere.")
    foot, ftop = c.footer([
        ("Method:", "Eurostat estimate from the Labour Force Survey. The number on the right is the average for women and men together."),
        ("Source:", f"Eurostat, Estimated average age of young people leaving the parental household (yth_demo_030), {YEAR}."),
    ], HEIGHT)

    PL, PR = 236, 920
    x0, x1 = 20, 34
    sx = lambda v: PL + (v - x0) / (x1 - x0) * (PR - PL)
    RT, RB = top + 60, ftop - 54
    row = (RB - RT) / len(d)

    svg.append(c.text(c.flush("A", 17, 700), top + 30, "Average age at leaving the parental home", 17, 700))
    svg.append(c.text(c.X1, top + 30, "Both", 17, 700, c.C["ink"], "end"))
    for v in range(20, 35, 2):
        svg.append(c.line(sx(v), RT - 8, sx(v), RB + 4, c.C["ctxl"]))
        svg.append(c.text(sx(v), RB + 28, v, 15, 400, c.C["ink2"], "middle"))

    for i, (k, r) in enumerate(d.iterrows()):
        cy = RT + row * (i + 0.5)
        eu, strong = k == "EU27_2020", k in ("EU27_2020", "HR", "FI")
        if eu:
            svg.append(f'<rect x="{c.X0 - 12}" y="{cy - row / 2 + 1:.1f}" width="{c.X1 - c.X0 + 24}" '
                       f'height="{row - 2:.1f}" rx="3" fill="{c.C["ctxl"]}" opacity=".55"/>')
        weight, colour = (700, c.C["ink"]) if strong else (400, c.C["ink2"])
        svg.append(c.text(c.flush(NAMES[k], 16, weight), cy + 5.5, NAMES[k], 16, weight, colour))
        a, b = sorted([r.women, r.men])
        svg.append(c.line(sx(a), cy, sx(b), cy, c.C["ctx"] if eu else c.C["ctxl"], 4, 'stroke-linecap="round"'))
        svg.append(c.dot(sx(r.women), cy, 7.5, c.C["apricot"]))
        svg.append(c.dot(sx(r.men), cy, 7.5, c.C["blue"]))
        svg.append(c.text(c.X1, cy + 5.5, f"{r.both:.1f}", 16, weight, colour, "end"))
        if i == 0:  # name the two colours once
            svg.append(c.text(sx(r.women) - 14, cy + 5.5, "Women", 16, 700, c.C["apricot"], "end"))
            svg.append(c.text(sx(r.men) + 14, cy + 5.5, "Men", 16, 700, c.C["blue"]))

    order = list(d.index)
    cyp = RT + row * (order.index("CY") + 0.5)
    mal = RT + row * (order.index("MT") + 0.5)
    nx = PL + 18
    svg.append(c.note(["Malta is the only", "country where young", "women move out later"], nx, cyp - 6))
    svg.append(c.arrow((nx + 60, cyp + 54), (nx + 90, mal + 2), (sx(d.loc["MT", ["women", "men"]].min()) - 14, mal)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "age-leaving-home.png", run)
