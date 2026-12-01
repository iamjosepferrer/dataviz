#!/usr/bin/env python3
"""
Brazil's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Brazil's 26 states and the Federal District, built with popgrid: 1,000 squares,
each one 0.1% of Brazil's GDP. Square count shows GDP, color shows GDP per person.

Run:
    python make_map.py               # rebuilds brazil-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current IBGE, ECB and IMF figures first

Data, committed so the published map stays reproducible:
    data.csv       IBGE Contas Regionais 2024 (GDP by state, current reais, published November 2026);
                   IBGE population estimates for 1 July 2024; IBGE land area by state
    imf_2024.csv   IMF GDP by country in U.S. dollars (checks the comparisons)
Reais are converted to euros at the ECB's 2024 average rate, and the IMF's dollars at the ECB's
2024 dollar rate.
"""

import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

YEAR = 2024
BRL_PER_EUR = 5.8282828125    # ECB reference rate, 2024 annual average
USD_PER_EUR = 1.08238046875   # ECB reference rate, 2024 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"
ISO = "BRA"

IBGE_GDP = "https://ftp.ibge.gov.br/Contas_Regionais/2024/xls/Especiais_2010_2024_xls.zip"
IBGE_POP = "https://apisidra.ibge.gov.br/values/t/6579/n3/all/v/9324/p/2024"
IBGE_AREA = "https://servicodados.ibge.gov.br/api/v3/malhas/estados/{}/metadados"
ECB_BRL = ("https://data-api.ecb.europa.eu/service/data/EXR/A.BRL.EUR.SP00.A"
           f"?startPeriod={YEAR}&endPeriod={YEAR}&format=csvdata")

# Abbreviation -> name in IBGE's tables and in popgrid (Natural Earth)
STATES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}
NORTH = ["AC", "AP", "AM", "PA", "RO", "RR", "TO"]   # IBGE's Norte region
TOP3 = ["SP", "RJ", "MG"]


# DATA

def shapes():
    s = common.admin1(ISO)
    s["region_name"] = s.region_name.str.strip().map({v: k for k, v in STATES.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(STATES):
        raise SystemExit("popgrid's states differ from IBGE's")
    return s


def load_regions(refresh=False):
    """GDP and GDP per person in euros, population and land area by state."""
    if not DATA_CSV.exists() or refresh:
        with zipfile.ZipFile(common.fetch("ibge_especiais_2024.zip", IBGE_GDP)) as archive:
            name = next(n for n in archive.namelist() if n.lower().endswith("tab01.xls"))
            table = pd.read_excel(io.BytesIO(archive.read(name)), header=None)
        year_col = next(c for c in table.columns if table.iloc[3, c] == YEAR)
        gdp = {str(n).strip(): float(v) * 1e6 for n, v in zip(table[0], table[year_col])}   # R$ millions
        sidra = json.loads(common.fetch(f"ibge_pop_{YEAR}.json", IBGE_POP).read_text())[1:]
        pop = {row["D1N"]: int(row["V"]) for row in sidra}
        land = {row["D1N"]: float(requests.get(IBGE_AREA.format(row["D1C"]), timeout=60).json()[0]["area"]["dimensao"])
                for row in sidra}
        rate = float(pd.read_csv(common.fetch(f"ecb_brl_{YEAR}.csv", ECB_BRL)).OBS_VALUE.iloc[0])
        if abs(rate - BRL_PER_EUR) > 1e-6:
            raise SystemExit(f"The ECB's {YEAR} rate is now {rate}: update BRL_PER_EUR")
        rows = [dict(code=code, name=name, label=code, gdp_brl=round(gdp[name]), pop=pop[name], land_km2=round(land[name], 1))
                for code, name in STATES.items()]
        pd.DataFrame(rows).sort_values("gdp_brl", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["gdp"] = table.gdp_brl.astype(float) / BRL_PER_EUR
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    return common.build_grids(shapes(), dict(zip(regions.code, regions.gdp_brl.astype(float))))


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
    largest = regions.loc[regions.land_km2.idxmax()]
    north = regions[regions.code.isin(NORTH)]
    richest = regions.loc[regions.per_person.idxmax()]
    heroes, used = {}, set()
    # The Dominican Republic is left out: its name is too long for Paraná's label
    for row in regions.iloc[:5].itertuples():
        codes = [c for c in common.bigger_than(row.gdp, imf, {"BRA", "DOM"}, k=4) if c not in used][:2 if row.Index == 0 else 1]
        used.update(codes)
        heroes[row.code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average, half=half,
        leader=leader, beaten=beaten, largest=largest, largest_squares=squares[largest.code],
        north_land=north.land_km2.sum() / land, north_gdp=north.share.sum(), top3=r.share[TOP3].sum(),
        leader_land=leader.land_km2 / land, richest=richest, richest_ratio=richest.per_person / average,
        heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "26 states and the Federal District": len(regions) == 27,
        "1,000 squares": sum(sq.values()) == 1000,
        "every state within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every state gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "São Paulo beats Belgium and Argentina": F["heroes"]["SP"] == ["BEL", "ARG"],
        "a square is about €2 billion": round(F["square"] / 1e9) == 2,
        "three states make over half": F["half"] == 3 and list(regions.code[:3]) == TOP3,
        "the top three print as 51%": round(F["top3"] * 100) == 51,
        "São Paulo is the largest economy": F["leader"].code == "SP",
        "São Paulo beats the 20 smallest combined": F["beaten"] == 20,
        "Amazonas is the largest state by land": F["largest"].code == "AM",
        "Amazonas earns 15 squares": F["largest_squares"] == 15,
        "the North prints as 45% of land": round(F["north_land"] * 100) == 45,
        "the North prints as 6% of GDP": round(F["north_gdp"] * 100) == 6,
        "the Federal District is highest per person": F["richest"].code == "DF",
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only the Federal District above the high end": sorted(regions.per_person)[-2] <= PC_HIGH < F["richest"].per_person,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 50,
    }
    common.check_claims(checks)


# DESIGN

INK = "#0B2416"
MUTED = "#55645B"
GREEN = "#139A4E"
# Brazil: the flag's gold below the national average, pale at it, the flag's green above it
RAMP = ["#9A6B00", "#E0A800", "#FFD95A", "#F1EFE4", "#86C9A0", "#139A4E", "#04582C"]
PC_LOW, PC_MID, PC_HIGH = 4_000, 9_500, 15_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    lead, rich, names = F["leader"], F["richest"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    notes["SP"] = ["Bigger than " + names[F["heroes"]["SP"][0]], "or " + names[F["heroes"]["SP"][1]]]
    return dict(
        title="Brazil’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Brazil’s GDP,",
            f"about €{F['square'] / 1e9:.0f} billion. {common.word(F['half']).capitalize()} states produce",
            "over half of it, while Amazonas, the",
            "largest state by land, earns just",
            f"{F['largest_squares']} squares.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"Brazil average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same States, Sized by Land",
        note=[
            "The North (outlined) has",
            f"{F['north_land'] * 100:.0f}% of Brazil’s land, but",
            f"only {F['north_gdp'] * 100:.0f}% of its GDP",
        ],
        stats=[
            dict(big=f"{F['top3'] * 100:.0f}%", note=["of Brazil’s GDP comes from", "three states: São Paulo,", "Rio de Janeiro, Minas Gerais"], gap=114, note_width=190),
            dict(big=money1(lead.gdp), note=[f"{lead['name']} out-produces", f"the {F['beaten']} smallest states", "combined"], gap=172, note_width=150),
            dict(title="Highest GDP per person", note=[f"Federal District, €{rich.per_person / 1e3:.0f}K,", f"or {F['richest_ratio']:.1f}x the average"], width=220),
        ],
        footer=[
            f"Source: IBGE, Contas Regionais {YEAR} (GDP by state, current reais), population estimates for 1 July {YEAR} and land area by state; IMF World",
            f"Economic Outlook ({YEAR} GDP by country). Converted to euros at the ECB’s {YEAR} averages of R${BRL_PER_EUR:.2f} and ${USD_PER_EUR:.2f} per euro. Squares are",
            f"whole-number shares (largest remainder method) of Brazil’s GDP, {money1(F['total'])}. The Federal District is shown at the top of the color scale.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 19, 270, 250, -30, 11


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=40, y=520, cell=7.4)


def north_outline(poster):
    """One outline around the seven states of the North in the land inset."""
    land = {}
    for landmass in poster.grids["land"]:
        for key, col, row in landmass:
            land[(col, row)] = key
    common.fill_holes(land)
    size = INSET["cell"]
    origin_x = INSET["x"] - min(c for c, _ in land) * size
    origin_y = INSET["y"] + (max(r for _, r in land) + 1) * size
    north = {cell for cell, key in land.items() if key in NORTH}
    edges = []
    for col, row in north:
        x, y = origin_x + col * size, origin_y - (row + 1) * size
        if (col - 1, row) not in north:
            edges.append(f"M{x:.2f} {y:.2f}V{y + size:.2f}")
        if (col + 1, row) not in north:
            edges.append(f"M{x + size:.2f} {y:.2f}V{y + size:.2f}")
        if (col, row + 1) not in north:
            edges.append(f"M{x:.2f} {y:.2f}H{x + size:.2f}")
        if (col, row - 1) not in north:
            edges.append(f"M{x:.2f} {y + size:.2f}H{x + size:.2f}")
    return f'<path d="{"".join(edges)}" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="square"/>'


P = dict(
    width=1200, height=1300,
    header=dict(title_size=136, subtitle_y=180, dek=(26, 230), legend=(34, 362, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    labels={
        "RR": dict(at=(-20, 11), out=(X(-22) - 2, Y(11) + 9), anchor="end"),
        "AC": dict(at=(-29, 6), out=(X(-29) + 9.5, Y(3) + 9), up=True),
        "AP": dict(at=(-11, 10), out=(X(-9) + 4, Y(12) + 4), up=True),
        "AL": dict(at=(12, 4), out=(X(13) + 4, Y(2) + 9), up=True),
        "SE": dict(at=(9, 2), out=(X(10) + 4, Y(0) + 9), up=True),
        "PB": dict(one_line=True),
        "PE": dict(one_line=True),
    },
    hero={"SP": dict(name=26, value=44), "RJ": dict(name=21, value=32), "MG": dict(name=20, value=30),
          "PR": dict(name=16, value=22), "RS": dict(name=13.5, value=20)},
    inset=dict(INSET, title=(40, 506, "start"), note=(40, 916), note_size=21, note_leading=26,
               arrow="M44 890C24 820 28 700 80 650"),
    band=dict(y=1190, x=44, accent=GREEN),
    footer_y=1226,
    extra=[north_outline],
)


def build_page(regions, grids, font_css, F=None):
    F = F or facts(regions, grids)
    data = {x.code: x for x in regions.itertuples()}
    # Offshore islands get single land squares far out at sea, so the inset leaves them out
    grids = dict(grids, land=[landmass for landmass in grids["land"] if len(landmass) >= 5])
    return common.GridPoster(S, data, grids, P, text_for(regions, F)).build(font_css)


def run(args):
    regions = load_regions(args.refresh)
    grids = build_grids(regions)
    F = facts(regions, grids, args.refresh)
    if not args.skip_checks:
        check_claims(regions, grids, F)
    return build_page(regions, grids, common.fetch_fonts(), F), P["width"], P["height"]


if __name__ == "__main__":
    common.cli(__doc__.split("\n")[1], HERE / "brazil-economy-by-gdp.png", run)
