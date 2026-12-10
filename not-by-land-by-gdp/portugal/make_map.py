#!/usr/bin/env python3
"""
Portugal's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Portugal's 9 regions (NUTS 2, 2024 version, with the Azores and Madeira),
built with popgrid: 1,000 squares, each one 0.1% of Portugal's GDP. Square count shows
GDP, color shows GDP per person.

Run:
    python make_map.py               # rebuilds portugal-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current Eurostat and IMF figures first

Data, committed so the published map stays reproducible:
    data.csv       Eurostat GDP (nama_10r_2gdp), population on 1 January 2024 and 2025
                   (demo_r_pjanaggr3, averaged for the year), land area (reg_area3)
    imf_2024.csv   IMF GDP by country in U.S. dollars (checks the comparisons)

Region boundaries are Eurostat's NUTS 2024 (GISCO), because Natural Earth's districts do not
follow the new Lisbon, Setúbal and Oeste e Vale do Tejo regions.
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
GISCO = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_01M_2024_4326_LEVL_2.geojson"

# NUTS 2 code -> (name on the graphic, short label)
REGIONS = {
    "PT11": ("Norte", "Norte"),
    "PT19": ("Centro", "Centro"),
    "PT1D": ("Oeste e Vale do Tejo", "Oeste e V. Tejo"),
    "PT1A": ("Greater Lisbon", "Greater Lisbon"),
    "PT1B": ("Setúbal Peninsula", "Setúbal Pen."),
    "PT1C": ("Alentejo", "Alentejo"),
    "PT15": ("Algarve", "Algarve"),
    "PT20": ("Azores", "Azores"),
    "PT30": ("Madeira", "Madeira"),
}
ISLANDS = ["PT20", "PT30"]


# DATA

def shapes():
    import geopandas as gpd
    nuts = gpd.read_file(common.fetch("gisco_NUTS_RG_01M_2024_4326_LEVL_2.geojson", GISCO))
    nuts = nuts[nuts.CNTR_CODE == "PT"].rename(columns={"NUTS_ID": "region_name"})[["region_name", "geometry"]]
    if set(nuts.region_name) != set(REGIONS):
        raise SystemExit("GISCO's regions differ from the ones in this script")
    return nuts.reset_index(drop=True)


def load_regions(refresh=False):
    """GDP in euros, population and land area for the 9 regions."""
    if not DATA_CSV.exists() or refresh:
        geo = list(REGIONS)
        gdp, _ = common.eurostat("nama_10r_2gdp", unit="MIO_EUR", time=YEAR, geo=geo)
        # Eurostat's average population for Portugal predates the revision for recent immigration,
        # so the year's population is the mean of the 1 January counts either side of it
        jan, _ = common.eurostat("demo_r_pjanaggr3", unit="NR", sex="T", age="TOTAL", geo=geo,
                                 time=[str(YEAR), str(YEAR + 1)])
        area, _ = common.eurostat("reg_area3", unit="KM2", landuse="L0008", geo=geo)
        rows = [dict(code=code, name=name, label=label, gdp=round(gdp[code][str(YEAR)] * 1e6),
                     pop=round((jan[code][str(YEAR)] + jan[code][str(YEAR + 1)]) / 2),
                     land_km2=[v for v in area[code].values() if v is not None][-1])
                for code, (name, label) in REGIONS.items()]
        pd.DataFrame(rows).sort_values("gdp", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["gdp"] = table.gdp.astype(float)
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    return common.build_grids(shapes(), dict(zip(regions.code, regions.gdp)))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

HEROES = ["PT1A", "PT11", "PT19"]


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
    heroes, used = {}, set()
    # Ukraine is left out: its GDP since 2022 says more about the war than about its size
    for code in HEROES:
        codes = [c for c in common.bigger_than(r.gdp[code], imf, {"PRT", "UKR"}, k=5, pool=common.EUROPE) if c not in used][:1]
        used.update(codes)
        heroes[code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average, leader=leader, beaten=beaten,
        leader_land=leader.land_km2 / land, alentejo_land=r.land_km2["PT1C"] / land, alentejo_gdp=r.share["PT1C"],
        alentejo_squares=squares["PT1C"],
        richest=regions.loc[regions.per_person.idxmax()], poorest=regions.loc[regions.per_person.idxmin()],
        heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "9 regions": len(regions) == 9,
        "1,000 squares": sum(sq.values()) == 1000,
        "every region within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "a square is about €290 million": round(F["square"] / 1e7) == 29,
        "Greater Lisbon is the largest economy": F["leader"].code == "PT1A",
        "Greater Lisbon prints as 31% of GDP": round(F["leader"].share * 100) == 31,
        "Greater Lisbon prints as 1.5% of land": round(F["leader_land"] * 1000) == 15,
        "Greater Lisbon beats the 6 smallest combined": F["beaten"] == 6,
        "the Alentejo prints as 29% of land": round(F["alentejo_land"] * 100) == 29,
        "the Alentejo prints as 4% of GDP": round(F["alentejo_gdp"] * 100) == 4,
        "Greater Lisbon is highest per person": F["richest"].code == "PT1A",
        "the Setúbal Peninsula is lowest per person": F["poorest"].code == "PT1B",
        "colour scale covers every region": regions.per_person.min() >= PC_LOW and regions.per_person.max() <= PC_HIGH,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 100,
    }
    common.check_claims(checks)


# DESIGN

INK = "#1B2218"
MUTED = "#5C6658"
GREEN = "#0B6B3A"
# Portugal: the flag's red below the national average, pale at it, its green above it
RAMP = ["#8E1A16", "#D2402F", "#F2A99A", "#F3EFE6", "#A6CFA9", "#3F925A", "#0B5A31"]
PC_LOW, PC_MID, PC_HIGH = 15_000, 25_600, 38_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, poor, names = F["leader"], F["richest"], F["poorest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="Portugal’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Portugal’s GDP,",
            f"about €{F['square'] / 1e6:.0f} million. Greater Lisbon makes",
            f"{lead.share * 100:.0f}% of it on {F['leader_land'] * 100:.1f}% of the land, while",
            f"the Alentejo, {F['alentejo_land'] * 100:.0f}% of the land, earns",
            f"{F['alentejo_squares']} squares.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K",
        legend_mean=f"Portugal average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same Regions, Sized by Land",
        note=[
            "The Alentejo (outlined)",
            f"is {F['alentejo_land'] * 100:.0f}% of Portugal’s",
            f"land, but {F['alentejo_gdp'] * 100:.0f}% of its GDP",
        ],
        stats=[
            dict(big=f"{lead.share * 100:.0f}%", note=["of Portugal’s GDP comes", "from Greater Lisbon, on", f"{F['leader_land'] * 100:.1f}% of its land"], gap=114, note_width=180),
            dict(big=money1(lead.gdp), note=["Greater Lisbon out-produces", f"the {F['beaten']} smallest regions", "combined"], gap=172, note_width=190),
            dict(title="GDP per person", note=[f"Greater Lisbon €{rich.per_person / 1e3:.0f}K,", f"Setúbal Peninsula €{poor.per_person / 1e3:.0f}K"], width=220),
        ],
        footer=[
            f"Source: Eurostat (GDP at current prices by region, {YEAR}; population on 1 January {YEAR} and {YEAR + 1}, averaged; land area, reg_area3; NUTS 2024 regions,",
            f"GISCO); IMF World Economic Outlook ({YEAR} GDP by country, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro). Squares are whole-number shares",
            f"(largest remainder method) of Portugal’s regional GDP, {money1(F['total'])}. Extra-regional GDP is left out. The Azores and Madeira are moved next to the mainland.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 17, 300, 236, -12, 41


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


# The Azores and Madeira sit in the open Atlantic south-west of Lisbon on both maps
ISLANDS_GDP = {"PT20": (-12, -11, 0), "PT30": (-12, -14, 1)}
ISLANDS_LAND = {"PT20": (-8, -21, 0), "PT30": (-8, -12, 1)}

def azores_label(poster):
    """The Azores' islands are only two squares tall: name and GDP sit above them, flush left."""
    region = poster.data["PT20"]
    x, y = X(ISLANDS_GDP["PT20"][0]), Y(ISLANDS_GDP["PT20"][1]) - 7
    return (S.text(x, y, region.label, 10, 600, "sans", INK, "start")
            + S.text(x + 44, y, S.money(region.gdp), 11.5, 700, "serif", INK, "start"))


P = dict(
    width=1200, height=1452,
    header=dict(title_size=116, subtitle_y=172, dek=(26, 226), legend=(70, 392, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y, pack=ISLANDS_GDP),
    labels={"PT20": dict(skip=True)},
    hero={"PT1A": dict(name=24, value=44), "PT11": dict(name=24, value=40), "PT19": dict(name=17, value=28)},
    inset=dict(x=950, y=330, cell=6, title=(1174, 312, "end"), note=(950, 800), note_size=21, note_leading=26,
               pack=ISLANDS_LAND, outline=["PT1C"], arrow="M1112 774C1124 732 1114 684 1094 652"),
    band=dict(y=1356, x=44, accent=GREEN),
    footer_y=1392,
    extra=[azores_label],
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
    common.cli(__doc__.split("\n")[1], HERE / "portugal-economy-by-gdp.png", run)
