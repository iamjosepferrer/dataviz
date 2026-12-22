"""
House prices in Portugal have risen 164% while pay rose 60% since 2015.

Small multiples for six euro countries, 2015 to 2025: the house price index against pay per employee,
both indexed to 2015 = 100 and before inflation. 4:5 (1080 x 1350) for LinkedIn and X.

    data.csv    house price index and compensation per employee by country and year (Eurostat snapshot)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as c  # noqa: E402

FIRST, LAST = 2015, 2025
HEIGHT = 1350
ORDER = ["PT", "NL", "IE", "ES", "DE", "IT"]  # euro countries only: pay is in euros


def download():
    years = list(range(FIRST, LAST + 1))
    p = c.eurostat("prc_hpi_a", purchase="TOTAL", unit="I15_A_AVG", geo=ORDER, time=years)
    w = c.eurostat("nama_10_lp_ulc", na_item="D1_SAL_PER", unit="EUR", geo=ORDER, time=years)
    out = p.rename(columns={"value": "house_price_index"})[["geo", "time", "house_price_index"]].merge(
        w.rename(columns={"value": "pay_per_employee_eur"})[["geo", "time", "pay_per_employee_eur"]], on=["geo", "time"])
    out.insert(1, "country", out.geo.map(c.EU))
    return out.rename(columns={"time": "year"}).sort_values(["geo", "year"])


def run(args):
    d = c.snapshot(HERE / "data.csv", download, args.refresh)
    P = d.pivot(index="year", columns="geo", values="house_price_index")
    Wg = d.pivot(index="year", columns="geo", values="pay_per_employee_eur")
    Wg = Wg / Wg.loc[FIRST] * 100
    c.check_claims({
        "Six countries, every year": P[ORDER].notna().all().all() and Wg[ORDER].notna().all().all(),
        "house prices in Portugal have risen 164%": round(P.loc[LAST, "PT"] - 100) == 164,
        "while pay rose 60%": round(Wg.loc[LAST, "PT"] - 100) == 60,
        "Portugal has the biggest rise of the six": (P.loc[LAST, ORDER]).idxmax() == "PT",
        "Italy, the exception: pay kept up": P.loc[LAST, "IT"] < Wg.loc[LAST, "IT"],
    })

    svg, top = c.header(["House prices in Portugal have risen 164%", "while pay rose 60% since 2015"],
                        "House prices against average pay per employee in six euro countries, both before inflation. "
                        f"The dotted line marks the {LAST} gap.")
    foot, ftop = c.footer([
        ("Method:", "pay is compensation per employee in euros, including employer social contributions. Both indexed to 2015 = 100."),
        ("Source:", f"Eurostat, House price index (prc_hpi_a) and labour productivity accounts (nama_10_lp_ulc). Recent pay is provisional."),
    ], HEIGHT)

    lead = c.flush("I", 17, 700)
    svg.append(c.text(lead, top + 30, "Index, 2015 = 100", 17, 700))
    svg.append(c.text(lead + 170, top + 30, "House prices", 17, 700, c.C["blue"]))
    svg.append(c.text(lead + 290, top + 30, "Pay per employee", 17, 700, c.C["apricot"]))

    cols, gx, gy = 3, 44, 56
    GT, GB = top + 64, ftop - 40
    pw = (c.X1 - c.X0 - gx * (cols - 1)) / cols
    ph = (GB - GT - gy) / 2
    y0, y1 = 96, 268
    for n, k in enumerate(ORDER):
        ox, oy = c.X0 + (n % cols) * (pw + gx), GT + (n // cols) * (ph + gy)
        t, b, l, r = oy + 34, oy + ph - 26, ox + 38, ox + pw - 40
        sx = lambda yr: l + (yr - FIRST) / (LAST - FIRST) * (r - l)
        sy = lambda v: b - (v - y0) / (y1 - y0) * (b - t)
        svg.append(c.text(c.flush(c.EU[k], 22, 800, ox), oy + 14, c.EU[k], 22, 800))
        for v in (100, 150, 200, 250):
            svg.append(c.line(l, sy(v), r, sy(v), c.C["ink"] if v == 100 else c.C["ctxl"], 1.2 if v == 100 else 1))
            svg.append(c.text(l - 8, sy(v) + 5, v, 14, 400, c.C["ink2"], "end"))
        svg.append(c.text(l, b + 24, FIRST, 14, 400, c.C["ink2"]))
        svg.append(c.text(r, b + 24, LAST, 14, 400, c.C["ink2"], "end"))
        hp = [(sx(yr), sy(P.loc[yr, k])) for yr in P.index]
        wp = [(sx(yr), sy(Wg.loc[yr, k])) for yr in Wg.index]
        svg.append(c.band(hp, wp))
        svg.append(c.polyline(wp, c.C["apricot"], 3.5))
        svg.append(c.polyline(hp, c.C["blue"], 3.5))
        hv, wv = P.loc[LAST, k], Wg.loc[LAST, k]
        hy, wy = sy(hv), sy(wv)
        svg.append(c.line(r, hy, r, wy, c.C["ink2"], 1.5, 'stroke-dasharray="3 3"'))  # the 2025 gap, kept quiet
        if abs(hy - wy) < 20:  # keep the two end labels apart
            hy, wy = (hy - 10, wy + 10) if hv >= wv else (hy + 10, wy - 10)
        svg.append(c.text(r + 8, hy + 6, f"{hv:.0f}", 17, 800, c.C["blue"]))
        svg.append(c.text(r + 8, wy + 6, f"{wv:.0f}", 17, 800, c.C["apricot"]))
        if k == "IT":
            tx, ty = sx(2022), sy(Wg.loc[2022, k])
            nx, ny = l + 6, sy(225)
            svg.append(c.note(["The exception:", "pay kept up"], nx, ny))
            svg.append(c.arrow((nx + 70, ny + 36), (tx - 10, ny + 40), (tx - 2, ty - 12)))
    return svg + foot, HEIGHT


if __name__ == "__main__":
    c.cli(__doc__.strip().splitlines()[0], HERE / "house-prices-vs-pay.png", run)
