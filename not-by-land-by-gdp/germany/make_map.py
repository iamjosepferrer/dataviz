#!/usr/bin/env python3
"""
Germany's Economy, Sized by 2025 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Germany's 16 states, built with popgrid: 1,000 squares, each one 0.1% of
Germany's GDP. Square count shows GDP, color shows GDP per person.

Run:
    python make_map.py               # rebuilds germany-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current VGRdL, Eurostat and IMF figures first

Data, committed so the published map stays reproducible:
    data.csv       VGRdL (the statistical offices of the federation and the states), GDP and
                   residents by state, 2025, calculation of March 2026; Eurostat land area (reg_area3)
    imf_2025.csv   IMF GDP by country in U.S. dollars (checks the comparisons)
"""

import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

YEAR = 2025
USD_PER_EUR = 1.129983   # ECB reference rate, 2025 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"
VGRDL = "https://www.statistikportal.de/sites/default/files/2026-03/vgrdl_r1b1_bs2025.xlsx"

# NUTS 1 code -> (name in VGRdL and in popgrid, name on the graphic, short label)
STATES = {
    "DE1": ("Baden-Württemberg", "Baden-Württemberg", "Baden-Württ."),
    "DE2": ("Bayern", "Bavaria", "Bavaria"),
    "DE3": ("Berlin", "Berlin", "Berlin"),
    "DE4": ("Brandenburg", "Brandenburg", "Brandenburg"),
    "DE5": ("Bremen", "Bremen", "Bremen"),
    "DE6": ("Hamburg", "Hamburg", "Hamburg"),
    "DE7": ("Hessen", "Hesse", "Hesse"),
    "DE8": ("Mecklenburg-Vorpommern", "Mecklenburg-Vorpommern", "Meckl.-Vorp."),
    "DE9": ("Niedersachsen", "Lower Saxony", "Lower Saxony"),
    "DEA": ("Nordrhein-Westfalen", "North Rhine-Westphalia", "N. Rhine-Westph."),
    "DEB": ("Rheinland-Pfalz", "Rhineland-Palatinate", "Rhineland-Pal."),
    "DEC": ("Saarland", "Saarland", "Saarland"),
    "DED": ("Sachsen", "Saxony", "Saxony"),
    "DEE": ("Sachsen-Anhalt", "Saxony-Anhalt", "Saxony-Anhalt"),
    "DEF": ("Schleswig-Holstein", "Schleswig-Holstein", "Schleswig-Holst."),
    "DEG": ("Thüringen", "Thuringia", "Thuringia"),
}
EAST = ["DE4", "DE8", "DED", "DEE", "DEG"]   # the five eastern states, without Berlin
SOUTH = ["DE1", "DE2"]


# DATA

def _vgrdl_year(sheet, scale):
    """{VGRdL state name: value} for YEAR from one table of the VGRdL workbook."""
    table = pd.read_excel(common.fetch("vgrdl_r1b1_bs2025.xlsx", VGRDL), sheet_name=sheet, header=None)
    names = [str(v).replace("_x000D_\n", "").replace("-", "") for v in table.iloc[2]]
    row = table[table[0].astype(str).str.strip() == str(YEAR)].iloc[0]   # first block: absolute values
    flat = lambda s: s.replace("-", "")
    return {name: float(row[names.index(flat(name))]) * scale for name, _, _ in STATES.values()}


def load_regions(refresh=False):
    """GDP in euros, residents and land area by state."""
    if not DATA_CSV.exists() or refresh:
        gdp = _vgrdl_year("1.1", 1e6)       # GDP at current prices, € millions
        pop = _vgrdl_year("13.", 1e3)       # residents, annual average, thousands
        area, _ = common.eurostat("reg_area3", unit="KM2", landuse="L0008", geo=list(STATES))
        rows = []
        for code, (shape, name, label) in STATES.items():
            land = [v for v in area[code].values() if v is not None][-1]
            rows.append(dict(code=code, shape=shape, name=name, label=label,
                             gdp=round(gdp[shape]), pop=round(pop[shape]), land_km2=land))
        pd.DataFrame(rows).sort_values("gdp", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["gdp"] = table.gdp.astype(float)
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    shapes = common.admin1("DEU")
    shapes["region_name"] = shapes.region_name.map({v[0]: k for k, v in STATES.items()})
    if shapes.region_name.isna().any():
        raise SystemExit("popgrid's states differ from VGRdL's")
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
    half = int((regions.share.cumsum() <= 0.5).sum() + 1)
    leader = regions.iloc[0]
    rest = regions.iloc[1:].sort_values("gdp")
    beaten = int((rest.gdp.cumsum() < leader.gdp).sum())
    land = regions.land_km2.sum()
    east = regions[regions.code.isin(EAST)]
    richest = regions.loc[regions.per_person.idxmax()]
    heroes, used = {}, set()
    for row in regions.iloc[:5].itertuples():
        codes = [c for c in common.bigger_than(row.gdp, imf, {"DEU"}, k=4, pool=common.EUROPE) if c not in used][:1]
        used.update(codes)
        heroes[row.code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average, half=half,
        leader=leader, beaten=beaten, east_land=east.land_km2.sum() / land, east_gdp=east.share.sum(),
        east_squares=sum(squares[c] for c in EAST), top3=regions.share.iloc[:3].sum(),
        richest=richest, richest_ratio=richest.per_person / average, heroes=heroes, r=r,
        berlin_land=r.land_km2["DE3"] / land, berlin_squares=squares["DE3"],
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "16 states": len(regions) == 16,
        "1,000 squares": sum(sq.values()) == 1000,
        "every state within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "a square is about €4.5 billion": round(F["square"] / 1e8) == 45,
        "three states make over half": F["half"] == 3 and list(regions.code[:3]) == ["DEA", "DE2", "DE1"],
        "the top three print as 54%": round(F["top3"] * 100) == 54,
        "North Rhine-Westphalia is the largest economy": F["leader"].code == "DEA",
        "North Rhine-Westphalia beats the 9 smallest combined": F["beaten"] == 9,
        "the east prints as 30% of land": round(F["east_land"] * 100) == 30,
        "the east prints as 11% of GDP": round(F["east_gdp"] * 100) == 11,
        "Hamburg is highest per person": F["richest"].code == "DE6",
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only Hamburg above the high end": sorted(regions.per_person)[-2] <= PC_HIGH < F["richest"].per_person,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 100,
    }
    common.check_claims(checks)


# DESIGN

INK = "#161616"
MUTED = "#5C5C5C"
RED = "#C0302B"
# Germany: the flag's gold below the national average, pale at it, the flag's red above it
RAMP = ["#8A6300", "#D4A017", "#F3D27A", "#F2EFE6", "#E8A39A", "#C93A31", "#7E1C17"]
PC_LOW, PC_MID, PC_HIGH = 35_000, 53_500, 72_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, names = F["leader"], F["richest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="Germany’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Germany’s GDP,",
            f"about €{F['square'] / 1e9:.1f} billion. {common.word(F['half']).capitalize()} western states",
            "produce over half of it, while the five",
            f"eastern states, {F['east_land'] * 100:.0f}% of the land, earn",
            f"{F['east_squares']} squares.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"Germany average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same States, Sized by Land",
        note=[
            "The five eastern states",
            f"(outlined) have {F['east_land'] * 100:.0f}% of the land,",
            f"but only {F['east_gdp'] * 100:.0f}% of the GDP",
        ],
        stats=[
            dict(big=f"{F['top3'] * 100:.0f}%", note=["of Germany’s GDP comes from", "North Rhine-Westphalia,", "Bavaria and Baden-Württemberg"], gap=114, note_width=200),
            dict(big=money1(lead.gdp), note=["North Rhine-Westphalia", f"out-produces the {F['beaten']}", "smallest states combined"], gap=184, note_width=170),
            dict(title="Highest GDP per person", note=[f"Hamburg, €{rich.per_person / 1e3:.0f}K,", f"or {F['richest_ratio']:.1f}x the average"], width=200),
        ],
        footer=[
            f"Source: VGRdL, the statistical offices of the federation and the states (GDP at current prices and residents by state, {YEAR}, calculated March 2026);",
            f"Eurostat (land area, reg_area3); IMF World Economic Outlook ({YEAR} GDP by country, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro).",
            f"Squares are whole-number shares (largest remainder method) of Germany’s GDP, {money1(F['total'])}. Hamburg is shown at the top of the color scale.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 22, 404, 236, -16, 18


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=40, y=560, cell=7)


def outline(keys):
    """One outline around a group of states in the land inset."""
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
        return f'<path d="{"".join(edges)}" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="square"/>'
    return draw


P = dict(
    width=1200, height=1420,
    header=dict(title_size=120, subtitle_y=172, dek=(26, 226), legend=(70, 372, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    labels={
        "DE4": dict(rect=(11, 1, 5, 1), one_line=True, n=9, v=11),      # Brandenburg: the strip south of Berlin
        "DE8": dict(rect=(7, 12, 5, 1), one_line=True, n=9, v=11),
        "DEE": dict(rect=(7, 1, 3, 2), n=8.5, v=11),
    },
    hero={"DEA": dict(name=22, value=40), "DE2": dict(name=24, value=40), "DE1": dict(name=17, value=34),
          "DE9": dict(name=17, value=28, dx=-18), "DE7": dict(name=18, value=28)},
    inset=dict(INSET, title=(40, 546, "start"), note=(40, 1000), note_size=21, note_leading=26,
               arrow="M44 974C24 900 40 820 120 760"),
    band=dict(y=1310, x=44, accent=RED),
    footer_y=1346,
    extra=[outline(EAST)],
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
    common.cli(__doc__.split("\n")[1], HERE / "germany-economy-by-gdp.png", run)
