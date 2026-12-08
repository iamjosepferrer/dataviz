#!/usr/bin/env python3
"""
France's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of France's 18 regions (13 in Europe, 5 overseas), built with popgrid: 1,000
squares, each one 0.1% of France's GDP. Square count shows GDP, color shows GDP per person.

Run:
    python make_map.py               # rebuilds france-economy-by-gdp.png from the snapshot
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

# NUTS code -> (Natural Earth region in popgrid, name on the graphic, short label)
REGIONS = {
    "FR1": ("Île-de-France", "Île-de-France", "Île-de-France"),
    "FRB": ("Centre-Val de Loire", "Centre-Val de Loire", "Centre-Val de Loire"),
    "FRC": ("Bourgogne-Franche-Comté", "Bourgogne-Franche-Comté", "Bourgogne-F.-C."),
    "FRD": ("Normandie", "Normandy", "Normandy"),
    "FRE": ("Hauts-de-France", "Hauts-de-France", "Hauts-de-France"),
    "FRF": ("Grand Est", "Grand Est", "Grand Est"),
    "FRG": ("Pays de la Loire", "Pays de la Loire", "Pays de la Loire"),
    "FRH": ("Bretagne", "Brittany", "Brittany"),
    "FRI": ("Nouvelle-Aquitaine", "Nouvelle-Aquitaine", "Nouvelle-Aquitaine"),
    "FRJ": ("Occitanie", "Occitanie", "Occitanie"),
    "FRK": ("Auvergne-Rhône-Alpes", "Auvergne-Rhône-Alpes", "Auvergne-Rhône-A."),
    "FRL": ("Provence-Alpes-Côte-d'Azur", "Provence-Alpes-Côte d’Azur", "Provence-A.-C. d’Azur"),
    "FRM": ("Corse", "Corsica", "Corsica"),
    "FRY1": ("Guadeloupe", "Guadeloupe", "Guadeloupe"),
    "FRY2": ("Martinique", "Martinique", "Martinique"),
    "FRY3": ("Guyane française", "French Guiana", "French Guiana"),
    "FRY4": ("Réunion", "Réunion", "Réunion"),
    "FRY5": ("Mayotte", "Mayotte", "Mayotte"),
}
OVERSEAS = ["FRY1", "FRY2", "FRY3", "FRY4", "FRY5"]


# DATA

def load_regions(refresh=False):
    """GDP in euros, population and land area for the 18 regions."""
    if not DATA_CSV.exists() or refresh:
        geo = list(REGIONS)
        gdp, _ = common.eurostat("nama_10r_2gdp", unit="MIO_EUR", time=YEAR, geo=geo)
        # Eurostat's average population for 2024 gives Nouvelle-Aquitaine and Occitanie the same
        # figure, so the year's population is the mean of the 1 January counts either side of it
        jan, _ = common.eurostat("demo_r_pjanaggr3", unit="NR", sex="T", age="TOTAL", geo=geo,
                                 time=[str(YEAR), str(YEAR + 1)])
        area, _ = common.eurostat("reg_area3", unit="KM2", landuse="L0008", geo=geo)
        rows = []
        for code, (shape, name, label) in REGIONS.items():
            land = [v for v in area[code].values() if v is not None][-1]
            pop = (jan[code][str(YEAR)] + jan[code][str(YEAR + 1)]) / 2
            rows.append(dict(code=code, shape=shape, name=name, label=label,
                             gdp=round(gdp[code][str(YEAR)] * 1e6), pop=round(pop), land_km2=land))
        pd.DataFrame(rows).sort_values("gdp", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["gdp"] = table.gdp.astype(float)
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    shapes = common.admin1("FRA", dissolve_by="region")
    shapes["region_name"] = shapes.region_name.str.strip().map({v[0]: k for k, v in REGIONS.items()})
    if shapes.region_name.isna().any() or set(shapes.region_name) != set(REGIONS):
        raise SystemExit("popgrid's regions differ from Eurostat's")
    return common.build_grids(shapes, dict(zip(regions.code, regions.gdp)))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    average = total / regions["pop"].sum()
    leader = regions.iloc[0]
    rest = regions.iloc[1:].sort_values("gdp")
    beaten = int((rest.gdp.cumsum() < leader.gdp).sum())
    land = regions.land_km2.sum()
    overseas = regions[regions.code.isin(OVERSEAS)]
    poorest = regions.loc[regions.per_person.idxmin()]
    heroes, used = {}, set()
    # Ukraine is left out: its GDP since 2022 says more about the war than about its size
    for row in regions.iloc[:5].itertuples():
        codes = [c for c in common.bigger_than(row.gdp, imf, {"FRA", "UKR"}, k=4, pool=common.EUROPE) if c not in used][:1]
        used.update(codes)
        heroes[row.code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average,
        leader=leader, beaten=beaten, leader_land=leader.land_km2 / land, guiana_land=r.land_km2["FRY3"] / land,
        guiana_gdp=r.share["FRY3"], guiana_squares=squares["FRY3"], overseas_gdp=overseas.share.sum(),
        overseas_squares=sum(squares[c] for c in OVERSEAS), poorest=poorest,
        richest=regions.loc[regions.per_person.idxmax()], heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "18 regions": len(regions) == 18,
        "1,000 squares": sum(sq.values()) == 1000,
        "every region within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every region gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "Île-de-France beats Poland": F["heroes"]["FR1"] == ["POL"],
        "a square is about €2.9 billion": round(F["square"] / 1e8) == 29,
        "Île-de-France is the largest economy": F["leader"].code == "FR1",
        "Île-de-France prints as 30% of GDP": round(F["leader"].share * 100) == 30,
        "Île-de-France prints as 2% of land": round(F["leader_land"] * 100) == 2,
        "Île-de-France beats the 12 smallest combined": F["beaten"] == 12,
        "French Guiana prints as 13% of land": round(F["guiana_land"] * 100) == 13,
        "French Guiana prints as 0.2% of GDP": round(F["guiana_gdp"] * 1000) == 2,
        "the overseas regions print as 1.9% of GDP": round(F["overseas_gdp"] * 1000) == 19,
        "Île-de-France is highest per person": F["richest"].code == "FR1",
        "Mayotte is lowest per person": F["poorest"].code == "FRY5",
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only Île-de-France above the high end": sorted(regions.per_person)[-2] <= PC_HIGH < F["richest"].per_person,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 100,
    }
    common.check_claims(checks)


# DESIGN

INK = "#10203F"
MUTED = "#566079"
BLUE = "#2B4FA0"
# France: red below the national average, pale at it, blue above it
RAMP = ["#7A1220", "#C23B45", "#EFA3A3", "#F3EFEA", "#A8BEE6", "#3E68B5", "#14347A"]
PC_LOW, PC_MID, PC_HIGH = 11_000, 42_400, 60_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, poor, names = F["leader"], F["richest"], F["poorest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="France’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of France’s GDP,",
            f"about €{F['square'] / 1e9:.1f} billion. Île-de-France, the Paris",
            f"region, produces {lead.share * 100:.0f}% of it on {F['leader_land'] * 100:.0f}% of",
            "the land. The five overseas regions",
            f"together earn {F['overseas_squares']} squares.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"France average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same Regions, Sized by Land",
        note=[
            "French Guiana (outlined) is",
            f"{F['guiana_land'] * 100:.0f}% of France’s land, but",
            f"{F['guiana_gdp'] * 100:.1f}% of its GDP",
        ],
        stats=[
            dict(big=f"{lead.share * 100:.0f}%", note=["of France’s GDP comes from", "Île-de-France, the region", "around Paris"], gap=114, note_width=190),
            dict(big=money1(lead.gdp), note=["Île-de-France out-produces", f"the {F['beaten']} smallest regions", "combined"], gap=184, note_width=180),
            dict(title="GDP per person", note=[f"Île-de-France €{rich.per_person / 1e3:.0f}K,", f"Mayotte €{poor.per_person / 1e3:.0f}K"], width=200),
        ],
        footer=[
            f"Source: Eurostat (GDP at current prices by region, {YEAR}; population on 1 January {YEAR} and {YEAR + 1}, averaged; land area, reg_area3); IMF World Economic",
            f"Outlook ({YEAR} GDP by country, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro). Squares are whole-number shares (largest remainder",
            f"method) of France’s GDP, {money1(F['total'])}. The overseas regions are moved next to mainland France. Île-de-France is shown at the top of the color scale.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 18, 292, 236, -24, 29


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=40, y=600, cell=6)


OVERSEAS_GDP = {"FRY4": (2, -13, 1), "FRY5": (7, -13, 1), "FRY3": (10, -13, 1), "FRY1": (14, -13, 1), "FRY2": (18, -13, 1)}


def overseas_labels(poster):
    """Name and GDP under each overseas region, and a caption above the row."""
    out, tops = [], []
    for key, (col, row, gap) in OVERSEAS_GDP.items():
        cells = [(c, r) for landmass in poster.grids["gdp"] for k, c, r in landmass if k == key]
        placed = common.pack(cells, col, row, gap)
        left = min(c for c, _ in placed)
        right = max(c for c, _ in placed) + 1
        bottom = min(r for _, r in placed)
        x, y = MAP_X + ((left + right) / 2 - COL0) * CELL, Y(bottom) + CELL
        region = poster.data[key]
        out.append(S.text(x, y + 13, region.label, 10, 600, "sans", INK))
        out.append(S.text(x, y + 26, S.money(region.gdp), 11.5, 700, "serif", INK))
        tops.append(Y(max(r for _, r in placed)))
    x0 = MAP_X + (min(col for col, _, _ in OVERSEAS_GDP.values()) - COL0) * CELL
    out.append(S.text(x0, min(tops) - 8, "Overseas regions", 11, 700, "sans", MUTED, "start"))
    # Corsica is one square wide: its label sits under it, flush with the map's right edge
    corsica = [(c, r) for landmass in poster.grids["gdp"] for k, c, r in landmass if k == "FRM"]
    right, bottom = MAP_X + (max(c for c, _ in corsica) + 1 - COL0) * CELL, Y(min(r for _, r in corsica)) + CELL
    out.append(S.text(right, bottom + 13, poster.data["FRM"].label, 10, 600, "sans", INK, "end"))
    out.append(S.text(right, bottom + 26, S.money(poster.data["FRM"].gdp), 11.5, 700, "serif", INK, "end"))
    return "".join(out)
OVERSEAS_LAND = {"FRY3": (-21, -13, 1), "FRY1": (-5, -15, 1), "FRY2": (-1, -15, 1), "FRY4": (3, -15, 1), "FRY5": (8, -15, 1)}

P = dict(
    width=1200, height=1236,
    header=dict(title_size=124, subtitle_y=172, dek=(26, 226), legend=(70, 372, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y, pack=OVERSEAS_GDP),
    labels={key: dict(skip=True) for key in [*OVERSEAS_GDP, "FRM"]},
    hero={"FR1": dict(name=30, value=56), "FRK": dict(name=17, value=30), "FRI": dict(name=15, value=24),
          "FRJ": dict(name=16, value=24), "FRL": dict(name=13, value=22)},
    inset=dict(INSET, title=(40, 586, "start"), note=(40, 980), note_size=21, note_leading=26, pack=OVERSEAS_LAND, outline=["FRY3"],
               arrow="M182 952C184 924 162 902 132 896"),
    band=dict(y=1126, x=44, accent=BLUE),
    footer_y=1162,
    extra=[overseas_labels],
)


def build_page(regions, grids, font_css, F=None):
    F = F or facts(regions, grids)
    data = {x.code: x for x in regions.itertuples()}
    poster = common.GridPoster(S, data, grids, P, text_for(regions, F))
    return poster.build(font_css)


def run(args):
    regions = load_regions(args.refresh)
    grids = build_grids(regions)
    F = facts(regions, grids, args.refresh)
    if not args.skip_checks:
        check_claims(regions, grids, F)
    return build_page(regions, grids, common.fetch_fonts(), F), P["width"], P["height"]


if __name__ == "__main__":
    common.cli(__doc__.split("\n")[1], HERE / "france-economy-by-gdp.png", run)
