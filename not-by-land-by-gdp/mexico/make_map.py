#!/usr/bin/env python3
"""
Mexico's Economy, Sized by 2025 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Mexico's 31 states and Mexico City, built with popgrid: 1,000 squares,
each one 0.1% of Mexico's GDP. Square count shows each state's share, color shows
GDP per person. Amounts are in euros, converted from pesos at the ECB's average
exchange rate for 2025.

Run:
    python make_map.py               # rebuilds mexico-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current figures first

Data, committed so the published map stays reproducible:
    data.csv       INEGI GDP by state at current prices, 2025 preliminary (PIBE, published
                   7 December 2026); CONAPO mid-year population, 2025; land area measured
                   on the map's states (Natural Earth) in an equal-area projection
    imf_2025.csv   IMF GDP by country in U.S. dollars (the comparisons)
"""

import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

YEAR = 2025
MXN_PER_EUR = 21.670477   # ECB reference rate, 2025 annual average
USD_PER_EUR = 1.129983    # ECB reference rate, 2025 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"
INEGI_GDP = "https://www.inegi.org.mx/contenidos/programas/pibent/2018/tabulados/ori/PIBE_2.xlsx"
CONAPO_POP = "http://conapo.segob.gob.mx/work/models/CONAPO/Datos_Abiertos/pry23/00_Pob_Mitad_1950_2070.csv"

# ISO 3166-2 code -> (name in INEGI's table, in CONAPO's, in popgrid, on the graphic, short label)
STATES = {
    "AGU": ("Aguascalientes", "Aguascalientes", "Aguascalientes", "Aguascalientes", "Ags."),
    "BCN": ("Baja California", "Baja California", "Baja California", "Baja California", "Baja California"),
    "BCS": ("Baja California Sur", "Baja California Sur", "Baja California Sur", "Baja California Sur", "B.C. Sur"),
    "CAM": ("Campeche", "Campeche", "Campeche", "Campeche", "Campeche"),
    "COA": ("Coahuila de Zaragoza", "Coahuila", "Coahuila", "Coahuila", "Coahuila"),
    "COL": ("Colima", "Colima", "Colima", "Colima", "Colima"),
    "CHP": ("Chiapas", "Chiapas", "Chiapas", "Chiapas", "Chiapas"),
    "CHH": ("Chihuahua", "Chihuahua", "Chihuahua", "Chihuahua", "Chihuahua"),
    "CMX": ("Ciudad de México", "Ciudad de México", "Distrito Federal", "Mexico City", "Mexico City"),
    "DUR": ("Durango", "Durango", "Durango", "Durango", "Durango"),
    "GUA": ("Guanajuato", "Guanajuato", "Guanajuato", "Guanajuato", "Guanajuato"),
    "GRO": ("Guerrero", "Guerrero", "Guerrero", "Guerrero", "Guerrero"),
    "HID": ("Hidalgo", "Hidalgo", "Hidalgo", "Hidalgo", "Hidalgo"),
    "JAL": ("Jalisco", "Jalisco", "Jalisco", "Jalisco", "Jalisco"),
    "MEX": ("México", "México", "México", "State of Mexico", "State of Mexico"),
    "MIC": ("Michoacán de Ocampo", "Michoacán", "Michoacán", "Michoacán", "Michoacán"),
    "MOR": ("Morelos", "Morelos", "Morelos", "Morelos", "Morelos"),
    "NAY": ("Nayarit", "Nayarit", "Nayarit", "Nayarit", "Nayarit"),
    "NLE": ("Nuevo León", "Nuevo León", "Nuevo León", "Nuevo León", "Nuevo León"),
    "OAX": ("Oaxaca", "Oaxaca", "Oaxaca", "Oaxaca", "Oaxaca"),
    "PUE": ("Puebla", "Puebla", "Puebla", "Puebla", "Puebla"),
    "QUE": ("Querétaro", "Querétaro", "Querétaro", "Querétaro", "Querétaro"),
    "ROO": ("Quintana Roo", "Quintana Roo", "Quintana Roo", "Quintana Roo", "Quintana Roo"),
    "SLP": ("San Luis Potosí", "San Luis Potosí", "San Luis Potosí", "San Luis Potosí", "San Luis Potosí"),
    "SIN": ("Sinaloa", "Sinaloa", "Sinaloa", "Sinaloa", "Sinaloa"),
    "SON": ("Sonora", "Sonora", "Sonora", "Sonora", "Sonora"),
    "TAB": ("Tabasco", "Tabasco", "Tabasco", "Tabasco", "Tabasco"),
    "TAM": ("Tamaulipas", "Tamaulipas", "Tamaulipas", "Tamaulipas", "Tamaulipas"),
    "TLA": ("Tlaxcala", "Tlaxcala", "Tlaxcala", "Tlaxcala", "Tlaxcala"),
    "VER": ("Veracruz de Ignacio de la Llave", "Veracruz", "Veracruz", "Veracruz", "Veracruz"),
    "YUC": ("Yucatán", "Yucatán", "Yucatán", "Yucatán", "Yucatán"),
    "ZAC": ("Zacatecas", "Zacatecas", "Zacatecas", "Zacatecas", "Zacatecas"),
}
TOP4 = ["CMX", "MEX", "NLE", "JAL"]


# DATA

def shapes():
    s = common.admin1("MEX")
    s["region_name"] = s.region_name.str.strip().map({v[2]: k for k, v in STATES.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(STATES):
        raise SystemExit("popgrid's states differ from INEGI's")
    return s


def load_regions(refresh=False):
    """Each state's GDP in euros, population and land area."""
    if not DATA_CSV.exists() or refresh:
        table = pd.read_excel(common.fetch("inegi_PIBE_2.xlsx", INEGI_GDP), sheet_name="Tabulado", header=None)
        years = next(i for i in range(len(table)) if str(table.iloc[i, 0]).strip() == "Concepto")
        col = next(c for c in table.columns if str(table.iloc[years, c]).startswith(str(YEAR)))
        # the block in current pesos starts at the row that reads "Millones de pesos" and nothing else
        start = next(i for i in range(len(table)) if str(table.iloc[i, 0]).strip() == "Millones de pesos")
        block = table.iloc[start + 1:start + 36]
        pesos = {str(n).strip(): float(v) * 1e6 for n, v in zip(block[0], block[col]) if isinstance(v, (int, float))}
        national = pesos["Estados Unidos Mexicanos"]
        people = pd.read_csv(common.fetch("conapo_pob_mitad_1950_2070.csv", CONAPO_POP), encoding="utf-8-sig")
        people = people[(people["AÑO"] == YEAR) & (people.CVE_GEO > 0)].groupby("ENTIDAD").POBLACION.sum()
        land = common.equal_area_km2(shapes())
        rows = [dict(code=code, name=name, label=label, gdp_mxn=round(pesos[inegi]), gdp=round(pesos[inegi] / MXN_PER_EUR),
                     pop=int(people[conapo]), land_km2=round(land[code], 1))
                for code, (inegi, conapo, _, name, label) in STATES.items()]
        out = pd.DataFrame(rows).sort_values("gdp", ascending=False)
        if abs(out.gdp_mxn.sum() / national - 1) > 1e-6:
            raise SystemExit("The states do not add up to INEGI's national total")
        out.to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["share"] = table.gdp / table.gdp.sum()
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def attach_baja(grids):
    """
    popgrid leaves the Baja California peninsula floating off Sonora, so it reads as an
    island. Slide it down and across until its north-east corner meets Sonora, as it does
    at the Colorado delta, easing the slide further south so the gulf stays open.
    """
    for landmass in grids["gdp"]:
        for cell in landmass:
            if cell[0] in ("BCN", "BCS"):
                cell[1] += 3 if cell[2] >= 24 else 1 if cell[2] >= 22 else 0
                cell[2] -= 4
    cells = {(c, r): key for landmass in grids["gdp"] for key, c, r in landmass}
    if len(cells) != 1000:
        raise SystemExit("Moving Baja California made two squares overlap")
    touching = lambda a, b: any(cells.get((c + dc, r + dr)) in b for (c, r), key in cells.items() if key in a
                                for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    if not touching({"BCN"}, {"SON"}) or touching({"BCS"}, {"SON", "SIN"}):
        raise SystemExit("Baja California should meet Sonora only in the north")
    return grids


def build_grids(regions):
    return attach_baja(common.build_grids(shapes(), dict(zip(regions.code, regions.gdp.astype(float)))))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    land = regions.land_km2.sum()
    per_person = regions.sort_values("per_person", ascending=False)
    heroes, used = {}, set()
    for code in TOP4:
        codes = [c for c in common.bigger_than(r.gdp[code], imf, {"MEX", "GRC"}, k=8) if c not in used and c in common.COMPARE_NAMES][:1]
        used.update(codes)
        heroes[code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, r=r, heroes=heroes,
        average=total / regions["pop"].sum(),
        city_share=r.share["CMX"], city_land=r.land_km2["CMX"] / land,
        top4=r.share[TOP4].sum(), order=list(regions.code[:4]),
        big_land=regions.sort_values("land_km2").iloc[-1], land=land,
        richest=per_person.iloc[0], poorest=per_person.iloc[-1],
        ratio=per_person.per_person.iloc[0] / per_person.per_person.iloc[-1],
        bottom=int((regions.gdp.sort_values().cumsum() < r.gdp["CMX"]).sum()),
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "31 states and Mexico City": len(regions) == 32,
        "1,000 squares": sum(sq.values()) == 1000,
        "every state within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every state gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "comparisons hold": all(F["heroes"][code] and r.gdp[code] > imf[c] for code in TOP4 for c in F["heroes"][code]),
        "a square is about €1.7 billion": round(F["square"] / 1e8) == 17,
        "Mexico City prints as 15% of GDP": round(F["city_share"] * 100) == 15,
        "Mexico City prints as 0.1% of land": round(F["city_land"] * 1000) == 1,
        "the top four are Mexico City, State of Mexico, Nuevo León, Jalisco": F["order"] == TOP4,
        "the top four print as 40%": round(F["top4"] * 100) == 40,
        "Mexico City out-produces the 13 smallest states": F["bottom"] == 13,
        "Chihuahua is the largest by land, 13% of it, 4% of GDP": F["big_land"].code == "CHH" and round(F["big_land"].land_km2 / F["land"] * 100) == 13 and round(F["big_land"].share * 100) == 4,
        "Mexico City is highest per person, Chiapas lowest": F["richest"].code == "CMX" and F["poorest"].code == "CHP",
        "the gap prints as 6x": round(F["ratio"]) == 6,
        "colour scale holds every state": regions.per_person.min() >= PC_LOW and regions.per_person.max() <= PC_HIGH,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 50,
    }
    common.check_claims(checks)


# DESIGN

INK = "#12261C"
MUTED = "#55665C"
GREEN = "#0B6B3F"
# Mexico: the flag's red below the national average, pale at it, the flag's green above it
RAMP = ["#8E1B1B", "#CE4A3A", "#F0B49E", "#F1EEE4", "#A8D5B5", "#2E8B57", "#0B5B36"]
PC_LOW, PC_MID, PC_HIGH = 4_000, 12_430, 28_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    names = common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items() if code != "MEX"}
    big = F["big_land"]
    return dict(
        title="Mexico’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Mexico’s GDP, about",
            f"€{F['square'] / 1e9:.1f} billion. Mexico City makes {F['city_share'] * 100:.0f}% of it",
            f"on {F['city_land'] * 100:.1f}% of the land. With three more",
            f"states, it makes {F['top4'] * 100:.0f}%.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K",
        legend_mean=f"Mexico average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same States, Sized by Land",
        note=[
            "Chihuahua (outlined), the",
            f"largest state, has {big.land_km2 / F['land'] * 100:.0f}% of",
            f"the land, but {big.share * 100:.0f}% of the GDP",
        ],
        stats=[
            dict(big=f"{F['top4'] * 100:.0f}%", note=["of Mexico’s GDP comes from", "Mexico City, the State of Mexico,", "Nuevo León and Jalisco"], gap=114, note_width=210),
            dict(big=f"{F['bottom']}", note=["of the smallest states", "combined produce less", "than Mexico City"], gap=74, note_width=160),
            dict(title=f"A {F['ratio']:.0f}x gap per person", note=[f"Mexico City €{F['richest'].per_person / 1e3:.0f}K,", f"Chiapas €{F['poorest'].per_person / 1e3:.1f}K"], width=220),
        ],
        footer=[
            f"Source: INEGI, GDP by state at current prices ({YEAR} preliminary, PIBE, published 7 December 2026), converted at the ECB’s {YEAR} average of {MXN_PER_EUR:.2f} pesos",
            f"per euro; CONAPO (mid-year population, {YEAR}); IMF World Economic Outlook ({YEAR} GDP by country, at ${USD_PER_EUR:.2f} per euro). Campeche’s GDP per person",
            f"reflects offshore oil. Squares are whole-number shares (largest remainder method) of Mexico’s GDP, {money1(F['total'])}.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 15, 60, 236, -34, 27


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


P = dict(
    width=1200, height=1070,
    header=dict(subtitle_y=180, dek=(60, 748), legend=(96, 866, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    labels={
        "MEX": dict(rect=(-5, 2, 11, 2), n=11, v=14),             # a ring around Mexico City: label its north side
        # two thin states: one line each, along their widest row
        "SLP": dict(rect=(-6, 9, 6, 1), one_line=True, n=8.5, v=10.5),
        "HID": dict(rect=(2, 4, 6, 1), one_line=True),
    },
    hero={"CMX": dict(name=20, value=36), "NLE": dict(name=15, value=24), "JAL": dict(name=15, value=24)},
    # the land map sits in the empty north-east, well away from the GDP map
    inset=dict(x=800, y=280, cell=5, title=(1160, 262, "end"), note=(850, 542), note_size=19, note_leading=24,
               highlight="CHH", highlight_label=False),
    band=dict(y=962, x=44, accent=GREEN),
    footer_y=998,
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
    common.cli(__doc__.split("\n")[1], HERE / "mexico-economy-by-gdp.png", run)
