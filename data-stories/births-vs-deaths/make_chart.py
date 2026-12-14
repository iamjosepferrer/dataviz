"""
The EU has had more deaths than births every year since 2012.

Live births and deaths per year in the 27 EU countries, counted within today's borders, 1961 to 2025.
4:5 (1080 x 1350) for LinkedIn and X.

    data.csv    live births and deaths per year, EU27_2020 (Eurostat snapshot)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as c  # noqa: E402

FIRST, LAST = 1961, 2025
HEIGHT = 1350


def download():
    d = c.eurostat("demo_gind", indic_de=["LBIRTH", "DEATH"], geo="EU27_2020")
    out = d.pivot(index="time", columns="indic_de", values="value").loc[FIRST:LAST]
    out = out.rename(columns={"LBIRTH": "live_births", "DEATH": "deaths"})[["live_births", "deaths"]].astype(int)
    return out.rename_axis("year").reset_index()


def run(args):
    s = c.snapshot(HERE / "data.csv", download, args.refresh).set_index("year") / 1e6
    gap = s.loc[LAST, "deaths"] - s.loc[LAST, "live_births"]
    c.check_claims({
        "Every year from 1961 to 2025": list(s.index) == list(range(FIRST, LAST + 1)),
        "more deaths than births every year since 2012": list(s.index[s.deaths > s.live_births]) == list(range(2012, LAST + 1)),
        "deaths outnumbered births by 1.35 million": round(gap, 2) == 1.35,
        "1964: 6.8 million babies, the peak": s.live_births.idxmax() == 1964 and round(s.loc[1964, "live_births"], 1) == 6.8,
        "Almost twice as many as in 2025": 1.9 < s.loc[1964, "live_births"] / s.loc[LAST, "live_births"] < 2,
    })

    svg, top = c.header(["The EU has had more deaths than births", "every year since 2012"],
                        "Live births and deaths in the 27 EU countries, counted within today's borders. "
                        f"In {LAST}, deaths outnumbered births by {gap:.2f} million.")
    foot, ftop = c.footer([
        ("Source:", f"Eurostat, Population change, demographic balance (demo_gind), {FIRST} to {LAST}. {LAST} figures are provisional."),
    ], HEIGHT)

    PL, PR, PT, PB = 104, c.X1 - 120, top + 70, ftop - 70
    y0, y1 = 3, 7
    sx = lambda t: PL + (t - FIRST) / (LAST - FIRST) * (PR - PL)
    sy = lambda v: PB - (v - y0) / (y1 - y0) * (PB - PT)

    svg.append(c.text(c.flush("M", 17, 700), top + 30, "Millions per year", 17, 700))
    for v in range(y0, y1 + 1):
        svg.append(c.line(PL, sy(v), c.X1, sy(v), c.C["ink"] if v == y0 else c.C["ctxl"], 1.2 if v == y0 else 1))
        svg.append(c.text(PL - 12, sy(v) + 5, f"{v}M", 15, 400, c.C["ink2"], "end"))
    for t in (1961, 1970, 1980, 1990, 2000, 2012, 2025):
        key = t == 2012
        svg.append(c.text(sx(t), PB + 28, t, 16 if key else 15, 800 if key else 400,
                          c.C["ink"] if key else c.C["ink2"], "middle"))
    svg.append(c.line(sx(2012), PT - 10, sx(2012), PB, c.C["ink2"], 1, 'stroke-dasharray="4 4"'))
    svg.append(c.text(sx(2012) - 10, PT + 4, "Deaths overtake births", 16, 700, c.C["ink"], "end"))

    since = s.loc[2012:]
    svg.append(c.band([(sx(t), sy(v)) for t, v in since.deaths.items()],
                      [(sx(t), sy(v)) for t, v in since.live_births.items()], opacity=0.8))
    svg.append(c.polyline([(sx(t), sy(v)) for t, v in s.deaths.items()], c.C["apricot"]))
    svg.append(c.polyline([(sx(t), sy(v)) for t, v in s.live_births.items()], c.C["blue"]))
    for v, label, colour in ((s.loc[LAST, "deaths"], "Deaths", c.C["apricot"]), (s.loc[LAST, "live_births"], "Births", c.C["blue"])):
        svg.append(c.dot(sx(LAST), sy(v), 7, colour))
        svg.append(c.text(sx(LAST) + 16, sy(v) - 2, label, 22, 800, colour))
        svg.append(c.text(sx(LAST) + 16, sy(v) + 22, f"{v:.1f} million", 17))

    px, py = sx(1964), sy(s.loc[1964, "live_births"])
    svg.append(c.dot(px, py, 7, c.C["blue"]))
    nx, ny = sx(1976), sy(6.62)
    svg.append(c.note(["1964: 6.8 million babies.", f"Almost twice as many as in {LAST}"], nx, ny))
    svg.append(c.arrow((nx - 8, ny - 8), ((nx + px) / 2, py - 34), (px + 14, py - 6)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "births-vs-deaths.png", run)
