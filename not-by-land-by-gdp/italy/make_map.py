#!/usr/bin/env python3
"""
Italy's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Italy's 20 regions, built with popgrid: 1,000 squares, each one 0.1% of
Italy's GDP. Square count shows GDP, color shows GDP per person.

Run:
    python make_map.py               # rebuilds italy-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current Eurostat and IMF figures first

Data, committed so the published map stays reproducible:
    data.csv       Eurostat GDP (nama_10r_2gdp), population on 1 January 2024 and 2025
                   (demo_r_pjanaggr3, averaged for the year), land area (reg_area3)
    imf_2024.csv   IMF GDP by country in U.S. dollars (checks the comparisons)
"""

import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

YEAR = 2024
USD_PER_EUR = 1.08238046875   # ECB reference rate, 2024 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"

# region code -> (Natural Earth region in popgrid, Eurostat NUTS 2 codes, name on the graphic, short label)
REGIONS = {
    "ITC1": ("Piemonte", ["ITC1"], "Piedmont", "Piedmont"),
    "ITC2": ("Valle d'Aosta", ["ITC2"], "Aosta Valley", "Aosta Valley"),
    "ITC3": ("Liguria", ["ITC3"], "Liguria", "Liguria"),
    "ITC4": ("Lombardia", ["ITC4"], "Lombardy", "Lombardy"),
    "ITF1": ("Abruzzo", ["ITF1"], "Abruzzo", "Abruzzo"),
    "ITF2": ("Molise", ["ITF2"], "Molise", "Molise"),
    "ITF3": ("Campania", ["ITF3"], "Campania", "Campania"),
    "ITF4": ("Apulia", ["ITF4"], "Apulia", "Apulia"),
    "ITF5": ("Basilicata", ["ITF5"], "Basilicata", "Basilicata"),
    "ITF6": ("Calabria", ["ITF6"], "Calabria", "Calabria"),
    "ITG1": ("Sicily", ["ITG1"], "Sicily", "Sicily"),
    "ITG2": ("Sardegna", ["ITG2"], "Sardinia", "Sardinia"),
    "ITH12": ("Trentino-Alto Adige", ["ITH1", "ITH2"], "Trentino-Alto Adige", "Trentino-A. A."),
    "ITH3": ("Veneto", ["ITH3"], "Veneto", "Veneto"),
    "ITH4": ("Friuli-Venezia Giulia", ["ITH4"], "Friuli-Venezia Giulia", "Friuli-V. G."),
    "ITH5": ("Emilia-Romagna", ["ITH5"], "Emilia-Romagna", "Emilia-Romagna"),
    "ITI1": ("Toscana", ["ITI1"], "Tuscany", "Tuscany"),
    "ITI2": ("Umbria", ["ITI2"], "Umbria", "Umbria"),
    "ITI3": ("Marche", ["ITI3"], "Marche", "Marche"),
    "ITI4": ("Lazio", ["ITI4"], "Lazio", "Lazio"),
}
SOUTH = ["ITF1", "ITF2", "ITF3", "ITF4", "ITF5", "ITF6", "ITG1", "ITG2"]   # the Mezzogiorno


# DATA

def load_regions(refresh=False):
    """GDP in euros, population and land area for the 20 regions."""
    if not DATA_CSV.exists() or refresh:
        geo = [n for _, nuts, _, _ in REGIONS.values() for n in nuts]
        gdp, _ = common.eurostat("nama_10r_2gdp", unit="MIO_EUR", time=YEAR, geo=geo)
        jan, _ = common.eurostat("demo_r_pjanaggr3", unit="NR", sex="T", age="TOTAL", geo=geo,
                                 time=[str(YEAR), str(YEAR + 1)])
        area, _ = common.eurostat("reg_area3", unit="KM2", landuse="L0008", geo=geo)
        rows = []
        for code, (shape, nuts, name, label) in REGIONS.items():
            rows.append(dict(
                code=code, shape=shape, name=name, label=label,
                gdp=round(sum(gdp[n][str(YEAR)] for n in nuts) * 1e6),
                pop=round(sum((jan[n][str(YEAR)] + jan[n][str(YEAR + 1)]) / 2 for n in nuts)),
                land_km2=sum([v for v in area[n].values() if v is not None][-1] for n in nuts)))
        pd.DataFrame(rows).sort_values("gdp", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["gdp"] = table.gdp.astype(float)
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    shapes = common.admin1("ITA", dissolve_by="region")
    shapes["region_name"] = shapes.region_name.map({v[0]: k for k, v in REGIONS.items()})
    if shapes.region_name.isna().any() or set(shapes.region_name) != set(REGIONS):
        raise SystemExit("popgrid's regions differ from Eurostat's")
    return common.build_grids(shapes, dict(zip(regions.code, regions.gdp)))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

HEROES = ["ITC4", "ITI4", "ITH3", "ITH5"]


def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    average = total / regions["pop"].sum()
    leader = regions.iloc[0]
    land = regions.land_km2.sum()
    south = regions[regions.code.isin(SOUTH)]
    heroes, used = {}, set()
    # Ukraine is left out: its GDP since 2022 says more about the war than about its size
    for code in HEROES:
        codes = [c for c in common.bigger_than(r.gdp[code], imf, {"ITA", "UKR"}, k=4, pool=common.EUROPE) if c not in used][:1]
        used.update(codes)
        heroes[code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average, leader=leader,
        south_land=south.land_km2.sum() / land, south_gdp=south.share.sum(), south_pop=south["pop"].sum() / regions["pop"].sum(),
        south_total=south.gdp.sum(), south_squares=sum(squares[c] for c in SOUTH),
        richest=regions.loc[regions.per_person.idxmax()], poorest=regions.loc[regions.per_person.idxmin()],
        heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "20 regions": len(regions) == 20,
        "1,000 squares": sum(sq.values()) == 1000,
        "every region within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every region gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "Lombardy beats Austria": F["heroes"]["ITC4"] == ["AUT"],
        "a square is about €2.2 billion": round(F["square"] / 1e8) == 22,
        "Lombardy is the largest economy": F["leader"].code == "ITC4",
        "Lombardy prints as 23% of GDP": round(F["leader"].share * 100) == 23,
        "Lombardy out-produces the whole South": F["leader"].gdp > F["south_total"],
        "the South prints as 41% of land": round(F["south_land"] * 100) == 41,
        "the South prints as 22% of GDP": round(F["south_gdp"] * 100) == 22,
        "the South holds a third of Italians": round(F["south_pop"] * 100) in (33, 34),
        "Trentino-Alto Adige is highest per person": F["richest"].code == "ITH12",
        "Calabria is lowest per person": F["poorest"].code == "ITF6",
        "colour scale covers every region": regions.per_person.min() >= PC_LOW and regions.per_person.max() <= PC_HIGH,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 100,
    }
    common.check_claims(checks)


# DESIGN

INK = "#14241C"
MUTED = "#56645C"
GREEN = "#1E7A45"
# Italy: the flag's red below the national average, pale at it, its green above it
RAMP = ["#7E1622", "#C8343F", "#F0A5A5", "#F2F0EA", "#9FCFAE", "#3C9A5F", "#0F5E33"]
PC_LOW, PC_MID, PC_HIGH = 20_000, 37_300, 56_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, poor, names = F["leader"], F["richest"], F["poorest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="Italy’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Italy’s GDP,",
            f"about €{F['square'] / 1e9:.1f} billion. Lombardy alone",
            "produces more than the eight regions",
            "of the South, home to a third",
            "of Italians.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K",
        legend_mean=f"Italy average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same Regions, Sized by Land",
        note=[
            "The South (outlined) has",
            f"{F['south_land'] * 100:.0f}% of Italy’s land, but",
            f"{F['south_gdp'] * 100:.0f}% of its GDP",
        ],
        stats=[
            dict(big=f"{lead.share * 100:.0f}%", note=["of Italy’s GDP comes from", "Lombardy, the region", "around Milan"], gap=114, note_width=180),
            dict(big=money1(lead.gdp), note=["Lombardy out-produces", "the whole South, all eight", "regions combined"], gap=184, note_width=180),
            dict(title="GDP per person", note=[f"Trentino-Alto Adige €{rich.per_person / 1e3:.0f}K,", f"Calabria €{poor.per_person / 1e3:.0f}K"], width=220),
        ],
        footer=[
            f"Source: Eurostat (GDP at current prices by region, {YEAR}; population on 1 January {YEAR} and {YEAR + 1}, averaged; land area, reg_area3); IMF World Economic",
            f"Outlook ({YEAR} GDP by country, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro). The South is Abruzzo, Molise, Campania, Apulia, Basilicata,",
            f"Calabria, Sicily and Sardinia. Squares are whole-number shares (largest remainder method) of Italy’s regional GDP, {money1(F['total'])}. Extra-regional GDP is left out.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 15, 334, 236, -28, 25


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=40, y=490, cell=4.5)


def outline(keys):
    """One outline around a group of regions in the land inset."""
    def draw(poster):
        land = {}
        for landmass in poster.grids["land"]:
            for key, col, row in landmass:
                land[(col, row)] = key
        common.fill_holes(land)
        size = INSET["cell"]
        origin_x = INSET["x"] - min(c for c, _ in land) * size
        origin_y = INSET["y"] + (max(r for _, r in land) + 1) * size
        group = {cell for cell, key in land.items() if key in keys}
        edges = []
        for col, row in group:
            x, y = origin_x + col * size, origin_y - (row + 1) * size
            if (col - 1, row) not in group:
                edges.append(f"M{x:.2f} {y:.2f}V{y + size:.2f}")
            if (col + 1, row) not in group:
                edges.append(f"M{x + size:.2f} {y:.2f}V{y + size:.2f}")
            if (col, row + 1) not in group:
                edges.append(f"M{x:.2f} {y:.2f}H{x + size:.2f}")
            if (col, row - 1) not in group:
                edges.append(f"M{x:.2f} {y + size:.2f}H{x + size:.2f}")
        return f'<path d="{"".join(edges)}" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="square"/>'
    return draw


P = dict(
    width=1200, height=1340,
    header=dict(title_size=130, subtitle_y=172, dek=(26, 226), legend=(70, 392, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y, move={"ITG1": (0, 2)}),   # Sicily, a little closer to Calabria
    labels={
        "ITC2": dict(at=(-27, 17), out=(MAP_X - 6, Y(17) + 9), anchor="end"),
        "ITG2": dict(at=(-19, -21), out=(X(-21), Y(-21) + 9), anchor="end"),
        "ITF5": dict(at=(19, -21), out=(X(22), Y(-22) + 11)),
        "ITF6": dict(at=(20, -26), out=(X(22), Y(-26) + 9)),
    },
    hero={"ITC4": dict(name=24, value=44), "ITI4": dict(name=18, value=30), "ITH3": dict(name=16, value=26),
          "ITH5": dict(name=15, value=24)},
    inset=dict(INSET, title=(40, 474, "start"), note=(40, 860), note_size=21, note_leading=26,
               arrow="M44 834C24 800 40 770 80 750"),
    band=dict(y=1250, x=44, accent=GREEN),
    footer_y=1286,
    extra=[outline(SOUTH)],
)


def build_page(regions, grids, font_css, F=None):
    F = F or facts(regions, grids)
    data = {x.code: x for x in regions.itertuples()}
    return common.GridPoster(S, data, grids, P, text_for(regions, F)).build(font_css)


def run(args):
    regions = load_regions(args.refresh)
    grids = build_grids(regions)
    F = facts(regions, grids, args.refresh)
    if not args.skip_checks:
        check_claims(regions, grids, F)
    return build_page(regions, grids, common.fetch_fonts(), F), P["width"], P["height"]


if __name__ == "__main__":
    common.cli(__doc__.split("\n")[1], HERE / "italy-economy-by-gdp.png", run)
