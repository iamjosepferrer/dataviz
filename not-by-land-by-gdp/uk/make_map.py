#!/usr/bin/env python3
"""
The UK's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of the UK's 12 nations and regions (ITL1), built with popgrid: 1,000 squares,
each one 0.1% of the UK's GDP. Square count shows GDP, color shows GDP per person.
Amounts are in euros.

Run:
    python make_map.py               # rebuilds uk-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current ONS and IMF figures first

Data, committed so the published map stays reproducible:
    data.csv       ONS regional GDP at current market prices and resident population, 2024
                   (released 23 September 2026), in pounds and in euros; land area measured
                   on the map's regions (Natural Earth) in an equal-area projection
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
GBP_PER_EUR = 0.84662         # ECB reference rate, 2024 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"
ONS = ("https://www.ons.gov.uk/file?uri=/economy/grossdomesticproductgdp/datasets/regionalgrossdomesticproductallnutslevelregions/"
       "1998to2024/regionalgrossdomesticproductgdpbyallinternationalterritoriallevelitlregions.xlsx")

# ITL1 code -> (Natural Earth region or nation, name on the graphic, short label)
REGIONS = {
    "TLC": ("North East", "North East", "North East"),
    "TLD": ("North West", "North West", "North West"),
    "TLE": ("Yorkshire and the Humber", "Yorkshire and the Humber", "Yorkshire"),
    "TLF": ("East Midlands", "East Midlands", "East Midlands"),
    "TLG": ("West Midlands", "West Midlands", "West Midlands"),
    "TLH": ("East", "East of England", "East of England"),
    "TLI": ("Greater London", "London", "London"),
    "TLJ": ("South East", "South East", "South East"),
    "TLK": ("South West", "South West", "South West"),
    "TLL": ("Wales", "Wales", "Wales"),
    "TLM": ("Scotland", "Scotland", "Scotland"),
    "TLN": ("Northern Ireland", "Northern Ireland", "Northern Ireland"),
}


# DATA

def shapes():
    """Natural Earth's English regions, and Scotland, Wales and Northern Ireland whole."""
    units = common.natural_earth_admin1()
    units = units[units.adm0_a3 == "GBR"].copy()
    units["region_name"] = units.region.where(units.geonunit == "England", units.geonunit)
    regions = units.dissolve("region_name").reset_index()[["region_name", "geometry"]]
    regions["geometry"] = regions.geometry.make_valid()
    regions["region_name"] = regions.region_name.map({v[0]: k for k, v in REGIONS.items()})
    if regions.region_name.isna().any() or set(regions.region_name) != set(REGIONS):
        raise SystemExit("Natural Earth's regions differ from the ONS's")
    return regions


def _ons_year(sheet):
    """{ITL1 code: value} for YEAR from one table of the ONS workbook."""
    table = pd.read_excel(common.fetch("ons_regional_gdp_1998to2024.xlsx", ONS), sheet_name=sheet, header=None)
    col = next(c for c in table.columns if str(table.iloc[1, c]).split(".")[0] == str(YEAR))
    rows = table[table[0].astype(str).str.strip() == "ITL1"]
    return {str(code).strip(): float(value) for code, value in zip(rows[1], rows[col])}


def load_regions(refresh=False):
    """GDP in pounds and euros, population and land area for the 12 nations and regions."""
    if not DATA_CSV.exists() or refresh:
        gdp_gbp = _ons_year("Table 5")      # GDP at current market prices, £ million
        pop = _ons_year("Table 6")          # resident population
        land = common.equal_area_km2(shapes())
        rows = [dict(code=code, name=name, label=label, gdp_gbp=round(gdp_gbp[code] * 1e6),
                     gdp=round(gdp_gbp[code] * 1e6 / GBP_PER_EUR), pop=round(pop[code]), land_km2=round(land[code], 1))
                for code, (_, name, label) in REGIONS.items()]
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
    # the South East is a thin ring around London, too narrow for a comparison
    for row in regions[regions.code.isin(HEROES)].itertuples():
        codes = [c for c in common.bigger_than(row.gdp, imf, {"GBR", "UKR"}, k=4, pool=common.EUROPE) if c not in used][:1]
        used.update(codes)
        heroes[row.code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average,
        leader=leader, beaten=beaten, leader_land=leader.land_km2 / land, top2=regions.share.iloc[:2].sum(),
        scotland_land=r.land_km2["TLM"] / land, scotland_gdp=r.share["TLM"], scotland_squares=squares["TLM"],
        richest=regions.loc[regions.per_person.idxmax()], poorest=regions.loc[regions.per_person.idxmin()],
        heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "12 nations and regions": len(regions) == 12,
        "1,000 squares": sum(sq.values()) == 1000,
        "every region within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "London beats Belgium": F["heroes"]["TLI"] == ["BEL"],
        "a square is about €3.4 billion": round(F["square"] / 1e8) == 34,
        "London is the largest economy": F["leader"].code == "TLI",
        "London prints as 23% of GDP": round(F["leader"].share * 100) == 23,
        "London is under 1% of land": F["leader_land"] < 0.01,
        "London and the South East print as 38%": list(regions.code[:2]) == ["TLI", "TLJ"] and round(F["top2"] * 100) == 38,
        "London beats the 5 smallest combined": F["beaten"] == 5,
        "Scotland prints as 32% of land": round(F["scotland_land"] * 100) == 32,
        "Scotland prints as 7.7% of GDP": round(F["scotland_gdp"] * 1000) == 77,
        "London is highest per person": F["richest"].code == "TLI",
        "the North East is lowest per person": F["poorest"].code == "TLC",
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only London above the high end": sorted(regions.per_person)[-2] <= PC_HIGH < F["richest"].per_person,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 100,
    }
    common.check_claims(checks)


# DESIGN

INK = "#0E1A3A"
MUTED = "#55607A"
NAVY = "#1F3A8A"
# The UK: the flag's red below the national average, pale at it, its blue above it
RAMP = ["#8B1020", "#C8102E", "#EFA0A8", "#F3F0EC", "#A9B6D9", "#3E5AA8", "#012169"]
PC_LOW, PC_MID, PC_HIGH = 34_000, 48_700, 65_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, poor, names = F["leader"], F["richest"], F["poorest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="The UK’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of the UK’s GDP,",
            f"about €{F['square'] / 1e9:.1f} billion. London and the South",
            f"East produce {F['top2'] * 100:.0f}% of it, while Scotland,",
            f"a third of the land, earns {F['scotland_squares']} squares.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"UK average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same Regions, Sized by Land",
        note=[
            "Scotland (outlined) is",
            f"{F['scotland_land'] * 100:.0f}% of the UK’s land, but",
            f"{F['scotland_gdp'] * 100:.1f}% of its GDP",
        ],
        stats=[
            dict(big=f"{lead.share * 100:.0f}%", note=["of the UK’s GDP comes from", "London, on less than 1%", "of its land"], gap=114, note_width=190),
            dict(big=money1(lead.gdp), note=["London out-produces the", f"{F['beaten']} smallest nations and", "regions combined"], gap=184, note_width=180),
            dict(title="GDP per person", note=[f"London €{rich.per_person / 1e3:.0f}K,", f"North East €{poor.per_person / 1e3:.0f}K"], width=200),
        ],
        footer=[
            f"Source: ONS, regional GDP at current market prices and resident population by ITL1 region, {YEAR} (released September 2026), converted at the ECB’s {YEAR} average of",
            f"£{GBP_PER_EUR:.4f} per euro; IMF World Economic Outlook ({YEAR} GDP by country, at ${USD_PER_EUR:.2f} per euro). Land area is measured on the map’s regions. Squares are",
            f"whole-number shares (largest remainder method) of the UK’s regional GDP, {money1(F['total'])}. Extra-regional GDP is left out. London is shown at the top of the color scale.",
        ],
    )


HEROES = ["TLI", "TLD", "TLH", "TLK"]
CELL, MAP_X, MAP_Y, COL0, ROW0 = 18, 508, 236, -18, 39


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


P = dict(
    width=1200, height=1420,
    header=dict(title_size=124, subtitle_y=172, dek=(26, 226), legend=(70, 372, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    labels={"TLJ": dict(rect=(0, -16, 12, 2), n=13, v=18)},   # the South East: the strip south of London
    hero={"TLI": dict(name=26, value=48), "TLD": dict(name=17, value=28),
          "TLH": dict(name=15, value=24), "TLK": dict(name=15, value=24, dx=-45, dy=78)},
    inset=dict(x=40, y=476, cell=5, title=(40, 460, "start"), note=(40, 930), note_size=21, note_leading=26,
               outline=["TLM"], arrow="M44 904C22 810 60 690 148 652"),
    band=dict(y=1330, x=44, accent=NAVY),
    footer_y=1366,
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
    common.cli(__doc__.split("\n")[1], HERE / "uk-economy-by-gdp.png", run)
