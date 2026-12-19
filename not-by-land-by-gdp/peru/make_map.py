#!/usr/bin/env python3
"""
Peru's Economy, Sized by 2025 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Peru's 24 departments and Callao, built with popgrid: 1,000 squares,
each one 0.1% of Peru's economic output. Square count shows each department's share,
color shows output per person.

INEI publishes gross value added by department; taxes on products are not split by
department. The shares come from that value added at current prices, and euro amounts
apply those shares to the IMF's 2025 GDP for Peru.

Run:
    python make_map.py               # rebuilds peru-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # downloads current figures first

Data, committed so the published map stays reproducible:
    data.csv       INEI gross value added by department at current prices, 2025 estimate
                   (PBI por Departamentos 2007-2025, published 30 June 2026); INEI population
                   estimated for 30 June 2025; land area measured on the map's departments
                   (Natural Earth) in an equal-area projection
    imf_2025.csv   IMF GDP by country in U.S. dollars (Peru's total and the comparisons)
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
INEI_GDP = "https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/pbi_peru_17.xlsx"
INEI_POP = "https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/proy_03_4.xlsx"

# ISO 3166-2 code -> (name in INEI's tables and in popgrid, name on the graphic)
DEPARTMENTS = {
    "AMA": ("Amazonas", "Amazonas"), "ANC": ("Áncash", "Áncash"), "APU": ("Apurímac", "Apurímac"),
    "ARE": ("Arequipa", "Arequipa"), "AYA": ("Ayacucho", "Ayacucho"), "CAJ": ("Cajamarca", "Cajamarca"),
    "CAL": ("Callao", "Callao"), "CUS": ("Cusco", "Cusco"), "HUV": ("Huancavelica", "Huancavelica"),
    "HUC": ("Huánuco", "Huánuco"), "ICA": ("Ica", "Ica"), "JUN": ("Junín", "Junín"),
    "LAL": ("La Libertad", "La Libertad"), "LAM": ("Lambayeque", "Lambayeque"), "LIM": ("Lima", "Lima"),
    "LOR": ("Loreto", "Loreto"), "MDD": ("Madre de Dios", "Madre de Dios"), "MOQ": ("Moquegua", "Moquegua"),
    "PAS": ("Pasco", "Pasco"), "PIU": ("Piura", "Piura"), "PUN": ("Puno", "Puno"),
    "SAM": ("San Martín", "San Martín"), "TAC": ("Tacna", "Tacna"), "TUM": ("Tumbes", "Tumbes"),
    "UCA": ("Ucayali", "Ucayali"),
}
AMAZON = ["LOR", "UCA", "MDD"]   # the three lowland rainforest departments


# DATA

def shapes():
    """popgrid's departments; Natural Earth draws Lima's province apart from the rest of the department."""
    s = common.admin1("PER")
    s["region_name"] = s.region_name.str.strip().replace({"Lima Province": "Lima"})
    s = s.dissolve(by="region_name", as_index=False)
    s["region_name"] = s.region_name.map({v[0]: k for k, v in DEPARTMENTS.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(DEPARTMENTS):
        raise SystemExit("popgrid's departments differ from INEI's")
    return s


def load_regions(refresh=False):
    """Each department's share of value added, GDP in euros, population and land area."""
    if not DATA_CSV.exists() or refresh:
        table = pd.read_excel(common.fetch("inei_pbi_departamentos.xlsx", INEI_GDP), sheet_name="cuadro4", header=None)
        table = table.dropna(axis=1, how="all")
        head = next(i for i in range(len(table)) if str(table.iloc[i, 0]).strip() == "Departamentos")
        col = next(c for c in table.columns if str(table.loc[table.index[head], c]).startswith(str(YEAR)))
        soles = {str(n).strip(): float(v) * 1e3 for n, v in zip(table.iloc[head + 1:, 0], table.loc[table.index[head + 1:], col])
                 if isinstance(v, (int, float)) and pd.notna(v)}
        # INEI's "Lima" row adds up Lima's province, the rest of the department and Callao
        if abs(soles["Lima"] - soles["Provincia de Lima"] - soles["Región Lima"] - soles["Prov. Const. del Callao"]) > 5e3:
            raise SystemExit("INEI's Lima row is no longer province + region + Callao")
        soles["Lima"] = soles["Provincia de Lima"] + soles["Región Lima"]
        soles["Callao"] = soles["Prov. Const. del Callao"]
        people = pd.read_excel(common.fetch("inei_proy_03.xlsx", INEI_POP), sheet_name="2024-2026", header=None)
        year_col = next(c for c in people.columns if (people[c] == YEAR).any())   # total, then men and women
        pop = {str(n).strip().replace("Prov. Const. del ", ""): int(m) + int(w)
               for code, n, m, w in zip(people[0], people[1], people[year_col + 1], people[year_col + 2])
               if str(code).isdigit() and int(code) > 0}
        land = common.equal_area_km2(shapes())
        rows = [dict(code=code, name=name, label=name, vab_pen=round(soles[inei]), pop=pop[inei], land_km2=round(land[code], 1))
                for code, (inei, name) in DEPARTMENTS.items()]
        out = pd.DataFrame(rows).sort_values("vab_pen", ascending=False)
        if abs(out.vab_pen.sum() / soles["Valor Agregado Bruto"] - 1) > 1e-6:
            raise SystemExit("The departments do not add up to INEI's value added")
        out.to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["share"] = table.vab_pen / table.vab_pen.sum()
    table["gdp"] = table.share * load_imf()["PER"]
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    return common.build_grids(shapes(), dict(zip(regions.code, regions.vab_pen.astype(float))))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

LATAM = {"BRA", "MEX", "ARG", "COL", "CHL", "ECU", "GTM", "CRI", "PAN", "URY", "BOL", "PRY", "SLV", "HND", "DOM"}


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
        lima=r.share["LIM"], capital=r.share[["LIM", "CAL"]].sum(), capital_land=r.land_km2[["LIM", "CAL"]].sum() / land,
        capital_pop=r["pop"][["LIM", "CAL"]].sum() / regions["pop"].sum(),
        amazon_land=amazon.land_km2.sum() / land, amazon_share=amazon.share.sum(),
        hero=common.bigger_than(r.gdp["LIM"], imf, {"PER"}, k=6, pool=LATAM)[:1],
        bottom=int((regions.gdp.sort_values().cumsum() < r.gdp["LIM"]).sum()),
        richest=per_person.iloc[0], second=per_person.iloc[1], poorest=per_person.iloc[-1],
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "24 departments and Callao": len(regions) == 25,
        "1,000 squares": sum(sq.values()) == 1000,
        "every department within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every department gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "Lima beats Ecuador": F["hero"] == ["ECU"] and r.gdp["LIM"] > imf["ECU"],
        "a square is about €300 million": round(F["square"] / 1e7) == 30,
        "Lima prints as 40%": round(F["lima"] * 100) == 40,
        "Lima and Callao print as 45% of output, 2.7% of land, 37% of people": round(F["capital"] * 100) == 45 and round(F["capital_land"] * 1000) == 27 and round(F["capital_pop"] * 100) == 37,
        "the Amazon three print as 43% of land and 3% of output": round(F["amazon_land"] * 100) == 43 and round(F["amazon_share"] * 100) == 3,
        "Lima out-produces the 20 smallest combined": F["bottom"] == 20,
        "Moquegua is highest per person, then Apurímac": F["richest"].code == "MOQ" and F["second"].code == "APU",
        "Moquegua prints as 3.7x the average": round(F["richest"].per_person / F["average"], 1) == 3.7,
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only Moquegua above the high end": F["second"].per_person <= PC_HIGH < F["richest"].per_person,
        "the average sits left of the scale's middle": PC_LOW < F["average"] < (PC_LOW + PC_HIGH) / 2,
        "the average prints as €8.8K": round(F["average"] / 100) == 88,
    }
    common.check_claims(checks)


# DESIGN

INK = "#2E1114"
MUTED = "#6B5558"
RED = "#B5121B"
# Peru: a linear scale from €4K to €20K. Gold at the low end, pale at the real middle (€12K), the flag's
# red at the high end. The national average is marked where it falls, left of the middle.
RAMP = ["#7A5A12", "#C99A2E", "#F0D690", "#F4EEE6", "#EFA39D", "#D2232A", "#8C0F17"]
PC_LOW, PC_HIGH = 4_000, 20_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, currency="€")


def text_for(regions, F):
    names = common.COMPARE_NAMES
    rich = F["richest"]
    return dict(
        title="Peru’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Peru’s GDP, about",
            f"€{F['square'] / 1e6:.0f} million. Lima and Callao make",
            f"{F['capital'] * 100:.0f}% of it on {F['capital_land'] * 100:.1f}% of the land, with",
            f"{F['capital_pop'] * 100:.0f}% of the people.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"Peru average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes={"LIM": ["Bigger than " + names[F["hero"][0]]]},
        magnifier=[],
        inset_title="The Same Departments, Sized by Land",
        note=[
            "Loreto, Ucayali and Madre de",
            f"Dios (outlined) have {F['amazon_land'] * 100:.0f}% of",
            f"the land, but {F['amazon_share'] * 100:.0f}% of the GDP",
        ],
        stats=[
            dict(big=f"{F['capital'] * 100:.0f}%", note=["of Peru’s GDP comes from", "Lima and Callao, on", f"{F['capital_land'] * 100:.1f}% of its land"], gap=114, note_width=190),
            dict(big=f"{F['bottom']}", note=["of the 25 departments", "combined produce less", "than Lima"], gap=74, note_width=160),
            dict(title="Highest GDP per person", note=[f"Moquegua €{rich.per_person / 1e3:.0f}K, {rich.per_person / F['average']:.1f}x the", "average (copper mining)"], width=230),
        ],
        footer=[
            f"Source: INEI, gross value added by department at current prices ({YEAR} estimate, published 30 June 2026), used for each department’s share; IMF World Economic",
            f"Outlook ({YEAR} GDP of Peru and of Ecuador, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro); INEI population estimated for 30 June {YEAR}. Taxes on products",
            f"are not split by department. Squares are whole-number shares (largest remainder method) of Peru’s GDP, €{F['total'] / 1e9:.0f}B.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 16, 452, 236, -17, 27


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
    width=1200, height=1220,
    header=dict(subtitle_y=180, dek=(40, 250), legend=(84, 372, 220)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y),
    labels={
        # The thin eastern edge: names to the right of the map
        "LOR": dict(at=(8, 25), out=(X(9) + 6, Y(25) + 9)),
        "UCA": dict(at=(16, 7), out=(X(18) + 6, Y(7) + 9)),
        "MDD": dict(at=(19, -1), out=(X(20) + 6, Y(-1) + 9)),
        "PUN": dict(at=(19, -6), out=(X(20) + 6, Y(-6) + 9)),
        # Two one-square-wide strips between Lima and Cusco: names on Lima's side
        "HUV": dict(at=(12, -2), out=(X(12) - 8, Y(-2) + 9), anchor="end"),
        "AYA": dict(at=(13, -5), out=(X(11) - 8, Y(-5) + 9), anchor="end"),
    },
    hero={"LIM": dict(name=26, value=46)},
    inset=dict(INSET, title=(60, 480, "start"), note=(60, 900), note_size=20, note_leading=25),
    band=dict(y=1100, x=44, accent=RED),
    footer_y=1136,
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
    common.cli(__doc__.split("\n")[1], HERE / "peru-economy-by-gdp.png", run)
