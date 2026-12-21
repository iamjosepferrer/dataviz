#!/usr/bin/env python3
"""
Chile's Economy, Sized by 2025 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Chile's 16 regions, built with popgrid: 1,000 squares, each one 0.1% of
Chile's GDP. Square count shows each region's share, color shows GDP per person.
Chile is over 4,000 km long and under 200 km wide, so both maps lie on their side:
north is on the left, the Andes on top and the Pacific below.

Shares come from the Banco Central de Chile's GDP by region at current prices. Its
extra-regional part (taxes and what cannot be placed in a region) is left out. Euro
amounts apply the shares to the IMF's 2025 GDP for Chile.

Run:
    python make_map.py               # rebuilds chile-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current figures first

Data, committed so the published map stays reproducible:
    data.csv       Banco Central de Chile GDP by region at current prices, 2025; INE
                   population projected for 30 June 2025 (base 2024); land area measured
                   on the map's regions (Natural Earth) in an equal-area projection
    imf_2025.csv   IMF GDP by country in U.S. dollars (Chile's total and the comparisons)
"""

import io
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

YEAR = 2025
USD_PER_EUR = 1.129983    # ECB reference rate, 2025 annual average
DATA_CSV = HERE / "data.csv"
IMF_CSV = HERE / f"imf_{YEAR}.csv"
BCCH_GDP = "https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/CCNN2018_PIB_REGIONAL_N"
INE_POP = ("https://www.ine.gob.cl/docs/default-source/proyecciones-de-poblacion/cuadros-estadisticos/"
           "proyecci%C3%B3n-base-2024/estimaciones-y-proyecciones-de-poblaci%C3%B3n-2002-2050_base-2024_nivel_regional_tabulados.xlsx")

# code -> (name in the Banco Central's table, in INE's, in popgrid, on the graphic), north to south
REGIONS = {
    "AP": ("Región de Arica y Parinacota", "ARICA Y PARINACOTA", "Arica y Parinacota", "Arica y Parinacota"),
    "TA": ("Región de Tarapacá", "TARAPACÁ", "Tarapacá", "Tarapacá"),
    "AN": ("Región de Antofagasta", "ANTOFAGASTA", "Antofagasta", "Antofagasta"),
    "AT": ("Región de Atacama", "ATACAMA", "Atacama", "Atacama"),
    "CO": ("Región de Coquimbo", "COQUIMBO", "Coquimbo", "Coquimbo"),
    "VS": ("Región de Valparaíso", "VALPARAÍSO", "Valparaíso", "Valparaíso"),
    "RM": ("Región Metropolitana de Santiago", "METROPOLITANA", "Región Metropolitana de Santiago", "Santiago Metropolitan"),
    "LI": ("Región del Libertador General Bernardo OHiggins", "O'HIGGINS", "Libertador General Bernardo O'Higgins", "O’Higgins"),
    "ML": ("Región del Maule", "MAULE", "Maule", "Maule"),
    "NB": ("Región de Ñuble", "ÑUBLE", "Ñuble", "Ñuble"),
    "BI": ("Región del Biobío", "BIOBÍO", "Bío-Bío", "Biobío"),
    "AR": ("Región de La Araucanía", "LA ARAUCANÍA", "La Araucanía", "Araucanía"),
    "LR": ("Región de Los Ríos", "LOS RÍOS", "Los Ríos", "Los Ríos"),
    "LL": ("Región de Los Lagos", "LOS LAGOS", "Los Lagos", "Los Lagos"),
    "AI": ("Región de Aysén del General Carlos Ibáñez del Campo", "AYSÉN", "Aisén del General Carlos Ibáñez del Campo", "Aysén"),
    "MA": ("Región de Magallanes y de la Antártica Chilena", "MAGALLANES", "Magallanes y Antártica Chilena", "Magallanes"),
}
FAR_SOUTH = ["AI", "MA"]


# DATA

def shapes():
    s = common.admin1("CHL")
    s["region_name"] = s.region_name.str.strip().map({v[2]: k for k, v in REGIONS.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(REGIONS):
        raise SystemExit("popgrid's regions differ from the Banco Central's")
    return s


def load_regions(refresh=False):
    """Each region's GDP share, GDP in euros, population and land area."""
    if not DATA_CSV.exists() or refresh:
        page = common.fetch("bcch_pib_regional.html", BCCH_GDP).read_text(encoding="utf-8")
        table = pd.read_html(io.StringIO(page), decimal=",", thousands=".")[0]
        pesos = {str(n).strip(): float(v) * 1e9 for n, v in zip(table["Serie"], table[str(YEAR)])}   # thousands of millions
        people = pd.read_excel(common.fetch("ine_cl_poblacion_regional.xlsx", INE_POP), sheet_name="Índice", header=None)
        head = next(i for i in range(len(people)) if "TERRITORIO" in [str(x).strip() for x in people.iloc[i]])
        place = next(c for c in people.columns if str(people.iloc[head, c]).strip() == "TERRITORIO")
        year = next(c for c in people.columns if str(people.iloc[head, c]).strip().split(".")[0] == str(YEAR))
        pop = {str(r[place]).strip(): int(r[year]) for _, r in people.iloc[head + 1:].iterrows()
               if str(r[place + 1]).strip() == "AMBOS SEXOS"}
        land = common.equal_area_km2(shapes())
        rows = [dict(code=code, name=name, label=name, gdp_clp=round(pesos[bcch]), pop=pop[ine], land_km2=round(land[code], 1))
                for code, (bcch, ine, _, name) in REGIONS.items()]
        out = pd.DataFrame(rows)
        if abs(out.gdp_clp.sum() / pesos["Subtotal regionalizado"] - 1) > 1e-4:
            raise SystemExit("The regions do not add up to the Banco Central's regional subtotal")
        out.to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["share"] = table.gdp_clp / table.gdp_clp.sum()
    table["gdp"] = table.share * load_imf()["CHL"]
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


def build_grids(regions):
    """
    popgrid's squares, with the far south brought in. popgrid leaves Aysén six rows below
    Los Lagos and Magallanes far to the south-east; both are set under Los Lagos, in their
    north to south order. No square changes region.
    """
    grids = common.build_grids(shapes(), dict(zip(regions.code, regions.gdp_clp.astype(float))))
    for landmass in grids["gdp"]:
        for cell in landmass:
            if cell[0] == "AI":
                cell[2] += 6
    # Magallanes comes as two pieces far to the south-east: its ten squares are redrawn as one block
    block = [(-6, -53), (-5, -53), (-4, -53), (-7, -54), (-6, -54), (-5, -54), (-4, -54), (-6, -55), (-5, -55), (-4, -55)]
    south = [cell for landmass in grids["gdp"] for cell in landmass if cell[0] == "MA"]
    if len(south) != len(block):
        raise SystemExit("Magallanes no longer has ten squares")
    for cell, (col, row) in zip(south, block):
        cell[1], cell[2] = col, row
    # Easter Island and the Juan Fernández Islands sit thousands of squares out in the Pacific
    grids["land"] = [landmass for landmass in grids["land"] if len(landmass) > 1 or landmass[0][1] > -20]
    if len({(c, r) for landmass in grids["gdp"] for _, c, r in landmass}) != 1000:
        raise SystemExit("Moving the far south made two squares overlap")
    return grids


# FACTS: every number on the graphic, computed here and checked in check_claims()

LATAM = {"BRA", "MEX", "ARG", "PER", "COL", "ECU", "GTM", "CRI", "PAN", "URY", "BOL", "PRY", "SLV", "HND", "DOM"}


def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    land = regions.land_km2.sum()
    per_person = regions.sort_values("per_person", ascending=False)
    south = regions[regions.code.isin(FAR_SOUTH)]
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, r=r, land=land,
        average=total / regions["pop"].sum(),
        rm=r.share["RM"], rm_land=r.land_km2["RM"] / land, rm_pop=r["pop"]["RM"] / regions["pop"].sum(),
        top2=r.share[["RM", "AN"]].sum(), order=list(regions.code[:2]),
        south_land=south.land_km2.sum() / land, south_share=south.share.sum(),
        south_squares=sum(squares[k] for k in FAR_SOUTH),
        hero=common.bigger_than(r.gdp["RM"], imf, {"CHL"}, k=6, pool=LATAM)[:1],
        bottom=int((regions.gdp.sort_values().cumsum() < r.gdp["RM"]).sum()),
        richest=per_person.iloc[0], second=per_person.iloc[1], poorest=per_person.iloc[-1],
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "16 regions": len(regions) == 16,
        "1,000 squares": sum(sq.values()) == 1000,
        "every region within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every region gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "Santiago beats Ecuador": F["hero"] == ["ECU"] and r.gdp["RM"] > imf["ECU"],
        "a square is about €316 million": round(F["square"] / 1e6) == 316,
        "Santiago prints as 42% of GDP, 2% of land, 40% of people": round(F["rm"] * 100) == 42 and round(F["rm_land"] * 100) == 2 and round(F["rm_pop"] * 100) == 40,
        "Santiago and Antofagasta lead and make over half": F["order"] == ["RM", "AN"] and F["top2"] > 0.5,
        "the far south prints as 31% of land, 2% of GDP, 17 squares": round(F["south_land"] * 100) == 31 and round(F["south_share"] * 100) == 2 and F["south_squares"] == 17,
        "Santiago out-produces the 13 smallest combined": F["bottom"] == 13,
        "Antofagasta is highest per person, then Atacama; Araucanía lowest": F["richest"].code == "AN" and F["second"].code == "AT" and F["poorest"].code == "AR",
        "Antofagasta prints as €59K, 3.8x the average": round(F["richest"].per_person / 1e3) == 59 and round(F["richest"].per_person / F["average"], 1) == 3.8,
        "colour scale: none below the low end, only Antofagasta above the high end": regions.per_person.min() >= PC_LOW and F["second"].per_person <= PC_HIGH < F["richest"].per_person,
        "the average prints as €15.8K, left of the scale's middle": round(F["average"] / 100) == 158 and F["average"] < (PC_LOW + PC_HIGH) / 2,
    }
    common.check_claims(checks)


# DESIGN

INK = "#0B1B3F"
MUTED = "#4F5A75"
RED = "#C8102E"
# Chile: a linear scale from €8K to €36K, the flag's red at the low end, pale at the real middle (€22K)
# and its blue at the high end. The national average is marked where it falls, left of the middle.
RAMP = ["#9E1B22", "#D9423C", "#F3B0A3", "#F2EEE8", "#9DB4DE", "#1F4FA3", "#0B2A6B"]
PC_LOW, PC_HIGH = 8_000, 36_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, currency="€")


def text_for(regions, F):
    names = common.COMPARE_NAMES
    rich = F["richest"]
    return dict(
        title="Chile’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Chile’s GDP, about",
            f"€{F['square'] / 1e6:.0f} million. The Santiago Metropolitan",
            f"region makes {F['rm'] * 100:.0f}% of it on {F['rm_land'] * 100:.0f}% of the land,",
            f"with {F['rm_pop'] * 100:.0f}% of the people.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low="€8K", legend_high="€36K+",
        legend_mean=f"Chile average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes={"RM": ["Bigger than " + names[F["hero"][0]]]},
        magnifier=[],
        inset_title="The Same Regions, Sized by Land",
        note=[
            "Aysén and Magallanes",
            f"(outlined) have {F['south_land'] * 100:.0f}% of",
            f"the land, but {F['south_share'] * 100:.0f}% of the",
            f"GDP: {F['south_squares']} squares",
        ],
        stats=[
            dict(big="2", note=["regions, Santiago and", "Antofagasta, make over", "half of Chile’s GDP"], gap=44, note_width=180),
            dict(big=f"{F['bottom']}", note=["of the 16 regions", "combined produce less", "than Santiago"], gap=74, note_width=160),
            dict(title="Highest GDP per person", note=[f"Antofagasta €{rich.per_person / 1e3:.0f}K, {rich.per_person / F['average']:.1f}x the", "average (copper and lithium)"], width=230),
        ],
        footer=[
            f"Source: Banco Central de Chile, GDP by region at current prices ({YEAR}), used for each region’s share; its extra-regional part is left out. IMF World Economic",
            f"Outlook ({YEAR} GDP of Chile and of Ecuador, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro); INE population projected for 30 June {YEAR} (base 2024).",
            f"Antofagasta, at €{rich.per_person / 1e3:.0f}K per person, is shown at the top of the color scale. Easter Island and the Juan Fernández Islands are left out of the land map. Squares are",
            f"whole-number shares (largest remainder method) of Chile’s GDP, €{F['total'] / 1e9:.0f}B.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 8.5, 770, 236, -10, 76


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


def right(at, col):
    """Name to the right of the map, level with the square it points at."""
    return dict(at=at, out=(X(col), Y(at[1]) + 8))


def left(at, col):
    return dict(at=at, out=(X(col), Y(at[1]) + 8), anchor="end")


INSET = dict(x=330, y=440, cell=5)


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
    width=1200, height=1544,
    header=dict(subtitle_y=180, dek=(40, 250), legend=(84, 372, 220)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    # Chile is a strip a few squares wide, so most names sit beside it
    labels={
        "AP": right((8, 74), 11), "TA": right((9, 67), 12), "AT": right((6, 36), 9), "CO": right((4, 26), 7),
        "VS": left((-6, 12), -9), "LI": right((8, -6), 11), "ML": right((1, -10), 4), "NB": left((-7, -12), -9),
        "AR": right((-1, -24), 2), "LR": right((-4, -30), -1), "LL": right((-6, -40), -3),
        "AI": right((-6, -50), -3), "MA": right((-4, -54), -1),
    },
    hero={"RM": dict(name=15, value=30)},
    inset=dict(INSET, title=(40, 474, "start"), note=(40, 1130), note_size=19, note_leading=24,
               arrow="M262 1122C284 1100 304 1086 327 1080"),
    band=dict(y=1414, x=44, accent=RED),
    footer_y=1448,
    extra=[outline(FAR_SOUTH)],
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
    common.cli(__doc__.split("\n")[1], HERE / "chile-economy-by-gdp.png", run)
