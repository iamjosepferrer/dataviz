#!/usr/bin/env python3
"""
Colombia's Economy, Sized by 2025 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Colombia's 32 departments and Bogotá, built with popgrid: 1,000 squares,
each one 0.1% of Colombia's GDP. Square count shows each department's share, color
shows GDP per person.

Shares come from DANE's GDP by department at current prices. Euro amounts apply those
shares to the IMF's 2025 GDP for Colombia.

Run:
    python make_map.py               # rebuilds colombia-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current figures first

Data, committed so the published map stays reproducible:
    data.csv       DANE GDP by department at current prices and GDP per person, 2025
                   provisional (Cuentas Nacionales Departamentales); population is the one
                   behind DANE's per person figure; land area measured on the map's
                   departments (Natural Earth) in an equal-area projection
    imf_2025.csv   IMF GDP by country in U.S. dollars (Colombia's total and the comparisons)
"""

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
DANE_GDP = "https://www.dane.gov.co/files/operaciones/PIB/anex-PIBDep-TotalDep-2025pr.xlsx"

# DIVIPOLA code -> (name in DANE's tables, name in popgrid, name on the graphic)
DEPARTMENTS = {
    "91": ("Amazonas", "Amazonas", "Amazonas"), "05": ("Antioquia", "Antioquia", "Antioquia"),
    "81": ("Arauca", "Arauca", "Arauca"), "08": ("Atlántico", "Atlántico", "Atlántico"),
    "11": ("Bogotá D.C.", "Bogota", "Bogotá"), "13": ("Bolívar", "Bolívar", "Bolívar"),
    "15": ("Boyacá", "Boyacá", "Boyacá"), "17": ("Caldas", "Caldas", "Caldas"),
    "18": ("Caquetá", "Caquetá", "Caquetá"), "85": ("Casanare", "Casanare", "Casanare"),
    "19": ("Cauca", "Cauca", "Cauca"), "20": ("Cesar", "Cesar", "Cesar"),
    "27": ("Chocó", "Chocó", "Chocó"), "23": ("Córdoba", "Córdoba", "Córdoba"),
    "25": ("Cundinamarca", "Cundinamarca", "Cundinamarca"), "94": ("Guainía", "Guainía", "Guainía"),
    "95": ("Guaviare", "Guaviare", "Guaviare"), "41": ("Huila", "Huila", "Huila"),
    "44": ("La Guajira", "La Guajira", "La Guajira"), "47": ("Magdalena", "Magdalena", "Magdalena"),
    "50": ("Meta", "Meta", "Meta"), "52": ("Nariño", "Nariño", "Nariño"),
    "54": ("Norte de Santander", "Norte de Santander", "N. de Santander"), "86": ("Putumayo", "Putumayo", "Putumayo"),
    "63": ("Quindío", "Quindío", "Quindío"), "66": ("Risaralda", "Risaralda", "Risaralda"),
    "88": ("San Andrés, Providencia y Santa Catalina (Archipiélago)", "San Andrés y Providencia", "San Andrés"),
    "68": ("Santander", "Santander", "Santander"), "70": ("Sucre", "Sucre", "Sucre"),
    "73": ("Tolima", "Tolima", "Tolima"), "76": ("Valle del Cauca", "Valle del Cauca", "Valle del Cauca"),
    "97": ("Vaupés", "Vaupés", "Vaupés"), "99": ("Vichada", "Vichada", "Vichada"),
}
KEY = {code: "D" + code for code in DEPARTMENTS}          # keys used on the map
AMAZON = ["D91", "D18", "D94", "D95", "D86", "D97"]       # DANE's Amazon region
TOP3 = ["D11", "D05", "D76"]


# DATA

def shapes():
    s = common.admin1("COL")
    s["region_name"] = s.region_name.str.strip().map({v[1]: KEY[k] for k, v in DEPARTMENTS.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(KEY.values()):
        raise SystemExit("popgrid's departments differ from DANE's")
    return s


def dane_table(path, sheet):
    """{department name: value for YEAR} from one sheet of DANE's workbook (the first block of years)."""
    table = pd.read_excel(path, sheet_name=sheet, header=None)
    head = next(i for i in range(len(table)) if str(table.iloc[i, 1]).strip() == "DEPARTAMENTOS")
    col = next(c for c in table.columns if str(table.iloc[head, c]).strip().startswith(str(YEAR)))
    return {str(n).strip(): float(v) for n, v in zip(table.iloc[head + 1:, 1], table.iloc[head + 1:, col])
            if isinstance(v, (int, float)) and pd.notna(v) and pd.notna(n)}


def load_regions(refresh=False):
    """Each department's GDP share, GDP in euros, population and land area."""
    if not DATA_CSV.exists() or refresh:
        path = common.fetch("dane_pib_total_departamento.xlsx", DANE_GDP)
        pesos = {k: v * 1e9 for k, v in dane_table(path, "Cuadro 1").items()}     # thousands of millions of pesos
        per_person = dane_table(path, "Cuadro 3")                                  # pesos per resident
        land = common.equal_area_km2(shapes())
        rows = [dict(code=KEY[code], name=name, label=name, gdp_cop=round(pesos[dane]),
                     pop=round(pesos[dane] / per_person[dane]), land_km2=round(land[KEY[code]], 1))
                for code, (dane, _, name) in DEPARTMENTS.items()]
        out = pd.DataFrame(rows).sort_values("gdp_cop", ascending=False)
        if abs(out.gdp_cop.sum() / pesos["COLOMBIA"] - 1) > 1e-6:
            raise SystemExit("The departments do not add up to DANE's national GDP")
        out.to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["share"] = table.gdp_cop / table.gdp_cop.sum()
    table["gdp"] = table.share * load_imf()["COL"]
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


# popgrid leaves one square of Caquetá and one of Meta stranded far from the rest of each
# department. Three squares change hands so both are in one piece; every count stays the same.
MEND = [((14, -30), "D50", "D18"), ((-1, -20), "D18", "D11"), ((8, -11), "D11", "D50")]


def build_grids(regions):
    grids = common.build_grids(shapes(), dict(zip(regions.code, regions.gdp_cop.astype(float))))
    cells = {(cell[1], cell[2]): cell for landmass in grids["gdp"] for cell in landmass}
    for spot, was, now in MEND:
        if cells[spot][0] != was:
            raise SystemExit(f"The grid changed: {spot} is no longer {was}")
        cells[spot][0] = now
    return grids


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

LATAM = {"BRA", "MEX", "ARG", "PER", "CHL", "ECU", "GTM", "CRI", "PAN", "URY", "BOL", "PRY", "SLV", "HND", "DOM"}


def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    land = regions.land_km2.sum()
    per_person = regions.sort_values("per_person", ascending=False)
    amazon = regions[regions.code.isin(AMAZON)]
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, r=r, land=land,
        average=total / regions["pop"].sum(),
        bogota=r.share["D11"], bogota_land=r.land_km2["D11"] / land, bogota_pop=r["pop"]["D11"] / regions["pop"].sum(),
        top3=r.share[TOP3].sum(), order=list(regions.code[:3]),
        amazon_land=amazon.land_km2.sum() / land, amazon_share=amazon.share.sum(),
        hero=common.bigger_than(r.gdp["D11"], imf, {"COL"}, k=6, pool=LATAM)[:1],
        bottom=int((regions.gdp.sort_values().cumsum() < r.gdp["D11"]).sum()),
        none=[x.name for x in regions.itertuples() if squares[x.code] == 0],
        richest=per_person.iloc[0], second=per_person.iloc[1], poorest=per_person.iloc[-1],
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "32 departments and Bogotá": len(regions) == 33,
        "1,000 squares": sum(sq.values()) == 1000,
        "every department within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "only Guainía and Vaupés get no square, each under 0.05% of GDP": sorted(F["none"]) == ["Guainía", "Vaupés"] and all(r.share[k] < 0.0005 for k in ("D94", "D97")),
        "Bogotá beats Costa Rica": F["hero"] == ["CRI"] and r.gdp["D11"] > imf["CRI"],
        "a square is about €405 million": round(F["square"] / 1e6 / 5) * 5 == 405,
        "Bogotá prints as 25% of GDP, under 0.2% of land, 15% of people": round(F["bogota"] * 100) == 25 and F["bogota_land"] < 0.002 and round(F["bogota_pop"] * 100) == 15,
        "the top three are Bogotá, Antioquia, Valle del Cauca, and make half": F["order"] == TOP3 and 0.5 <= F["top3"] < 0.505,
        "the six Amazon departments print as 35% of land and 1% of GDP": round(F["amazon_land"] * 100) == 35 and round(F["amazon_share"] * 100) == 1,
        "Bogotá out-produces the 24 smallest combined": F["bottom"] == 24,
        "Bogotá is highest per person, Vichada lowest": F["richest"].code == "D11" and F["poorest"].code == "D99",
        "colour scale holds every department": regions.per_person.min() >= PC_LOW and regions.per_person.max() <= PC_HIGH,
        "the average prints as €7.6K": round(F["average"] / 100) == 76,
    }
    common.check_claims(checks)


# DESIGN

INK = "#0B1B3F"
MUTED = "#4F5A75"
BLUE = "#1F4FA3"
# Colombia: a linear scale from €1.5K to €13.5K, the flag's yellow at the low end and its blue at the
# high end. The national average is marked where it falls.
RAMP = ["#A87400", "#F2C200", "#FBE38A", "#F1EEE4", "#93ABDD", "#1F4FA3", "#0B2A6B"]
PC_LOW, PC_HIGH = 1_500, 13_500
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, currency="€")


def text_for(regions, F):
    names = common.COMPARE_NAMES
    return dict(
        title="Colombia’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Colombia’s GDP, about",
            f"€{F['square'] / 1e6:.0f} million. Bogotá makes {F['bogota'] * 100:.0f}% of it",
            f"on under 0.2% of the land, with {F['bogota_pop'] * 100:.0f}% of",
            "the people.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low="€1.5K", legend_high="€13.5K",
        legend_mean=f"Colombia average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes={"D11": ["Bigger than " + names[F["hero"][0]]]},
        magnifier=[],
        inset_title="The Same Departments, Sized by Land",
        note=[
            "The six Amazon departments",
            f"(outlined) have {F['amazon_land'] * 100:.0f}% of the",
            f"land, but {F['amazon_share'] * 100:.0f}% of the GDP",
        ],
        stats=[
            dict(big="50%", note=["of Colombia’s GDP comes from", "Bogotá, Antioquia and", "Valle del Cauca"], gap=114, note_width=190),
            dict(big=f"{F['bottom']}", note=["of the 33 departments", "combined produce less", "than Bogotá"], gap=74, note_width=160),
            dict(title="Too small for a square", note=["Guainía and Vaupés, each", "under 0.05% of the GDP"], width=220),
        ],
        footer=[
            f"Source: DANE, GDP by department at current prices and GDP per person ({YEAR} provisional), used for each department’s share and population; IMF World",
            f"Economic Outlook ({YEAR} GDP of Colombia and of Costa Rica, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro). The Amazon departments are Amazonas,",
            f"Caquetá, Guainía, Guaviare, Putumayo and Vaupés. Squares are whole-number shares (largest remainder method) of Colombia’s GDP, €{F['total'] / 1e9:.0f}B.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 15, 480, 236, -17, 25


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=70, y=500, cell=6)


def outline(keys):
    """One outline around a group of departments in the land inset."""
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
    width=1200, height=1280,
    header=dict(title_size=118, subtitle_y=180, dek=(40, 250), legend=(84, 372, 220)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y, pack={"D88": (-12, 19, 0)}),
    labels={
        # the eastern plains: names to the right of the map
        "D99": dict(at=(22, 3), out=(X(23) + 6, Y(4) + 4)),
        "D81": dict(at=(22, 2), out=(X(23) + 6, Y(2) + 9)),
        # the Amazon departments, a handful of squares at the southern tip
        "D95": dict(at=(13, -30), out=(X(12) - 6, Y(-30) + 9), anchor="end"),
        "D18": dict(at=(14, -31), out=(X(16), Y(-31) + 6)),
        "D91": dict(at=(14, -32), out=(X(16), Y(-33) + 9)),
        "D86": dict(at=(-1, -21), out=(X(-2) - 6, Y(-21) + 9), anchor="end"),
    },
    hero={"D11": dict(name=24, value=42)},
    inset=dict(INSET, title=(60, 480, "start"), note=(60, 900), note_size=20, note_leading=25),
    band=dict(y=1164, x=44, accent=BLUE),
    footer_y=1200,
    extra=[outline(AMAZON)],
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
    common.cli(__doc__.split("\n")[1], HERE / "colombia-economy-by-gdp.png", run)
