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
    # jf-dataviz-style tokens. Its sizes are set for a 720 px card, so on this 1080 px canvas they run at 1.5x.
    c.C.update(card="#EBE3D4", muted="#5E6170", grid="#DAD0BF")
    d = c.snapshot(HERE / "data.csv", download, args.refresh).set_index("geo").sort_values(["both", "men"])
    c.check_claims({
        "27 EU countries and the EU average": len(d.dropna()) == 28,
        "Croatians leave latest, Finns earliest": d.drop("EU27_2020").both.idxmax() == "HR" and d.both.idxmin() == "FI",
        "10 years later": 10 <= d.loc["HR", "both"] - d.loc["FI", "both"] < 10.5,
        "Malta is the only country where young women move out later": list(d.index[d.women > d.men]) == ["MT"],
    })

    svg, top = c.header(["Young Croatians leave their parents' home", "10 years later than young Finns"],
                        f"Average age at leaving the parental home, {YEAR}. Men stay longer almost everywhere.",
                        size=44, dek_size=25, byline_size=21)
    foot, ftop = c.footer([
        ("Method:", "Labour Force Survey estimate. Both: women and men together."),
        ("Source:", f"Eurostat (yth_demo_030), {YEAR}."),
    ], HEIGHT, size=21)

    PL, PR = 262, 920
    x0, x1 = 20, 34
    sx = lambda v: PL + (v - x0) / (x1 - x0) * (PR - PL)
    RT, RB = top + 46, ftop - 64
    row = (RB - RT) / len(d)

    svg.append(c.text(c.X1, RT - 14, "Both", 22, 700, c.C["ink"], "end"))
    for v in range(20, 35, 2):
        svg.append(c.line(sx(v), RT - 4, sx(v), RB + 2, c.C["grid"]))
        svg.append(c.text(sx(v), RB + 36, v, 22, 400, c.C["ink2"], "middle"))

    for i, (k, r) in enumerate(d.iterrows()):
        cy = RT + row * (i + 0.5)
        eu, strong = k == "EU27_2020", k in ("EU27_2020", "HR", "FI")
        if eu:
            svg.append(f'<rect x="{c.X0 - 12}" y="{cy - row / 2 + 1:.1f}" width="{c.X1 - c.X0 + 24}" '
                       f'height="{row - 2:.1f}" rx="3" fill="{c.C["grid"]}"/>')
        weight, colour = (700, c.C["ink"]) if strong else (400, c.C["ink2"])
        svg.append(c.text(c.flush(NAMES[k], 24, weight), cy + 8, NAMES[k], 24, weight, colour))
        a, b = sorted([r.women, r.men])
        svg.append(c.line(sx(a), cy, sx(b), cy, c.C["ctx"] if eu else c.C["ctxl"], 5, 'stroke-linecap="round"'))
        svg.append(c.dot(sx(r.women), cy, 9, c.C["apricot"], ring=3))
        svg.append(c.dot(sx(r.men), cy, 9, c.C["blue"], ring=3))
        svg.append(c.text(c.X1, cy + 8, f"{r.both:.1f}", 24, weight, colour, "end"))
        if i == 0:  # name the two colours once
            svg.append(c.text(sx(r.women) - 16, cy + 8, "Women", 22, 700, c.C["apricot"], "end"))
            svg.append(c.text(sx(r.men) + 16, cy + 8, "Men", 22, 700, c.C["blue"]))

    order = list(d.index)
    cyp = RT + row * (order.index("CY") + 0.5)
    mal = RT + row * (order.index("MT") + 0.5)
    nx = PL + 4
    svg.append(c.note(["Malta is the only", "country where young", "women move out later"], nx, cyp - 30, step=27, size=22))
    svg.append(c.arrow((nx + 70, cyp + 36), (nx + 100, mal + 2), (sx(d.loc["MT", ["women", "men"]].min()) - 16, mal)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "age-leaving-home.png", run)
