#!/usr/bin/env python3
"""
Argentina's Economy, Sized by 2024 GDP, Not Land
Josep Ferrer, databites.tech

Tiled map of Argentina's 23 provinces and the City of Buenos Aires, built with popgrid:
1,000 squares, each one 0.1% of Argentina's economic output. Square count shows each
province's share, color shows output per person.

Argentina publishes no official GDP by province. The shares come from CEPAL's provincial
estimates of gross value added, which are at constant 2004 prices: they follow how much
each province produces, not how its prices moved. Euro amounts apply those shares to the
IMF's 2024 GDP for Argentina.

Run:
    python make_map.py               # rebuilds argentina-economy-by-gdp.png from the snapshot
    python make_map.py --refresh     # rebuilds data.csv; CEPAL's site blocks scripts, so download
                                     # Jurisdiccion_52sectores.xlsx by hand into ../.cache/ first

Data, committed so the published map stays reproducible:
    data.csv       CEPAL provincial gross value added, 2024 (preliminary, update of March 2026);
                   INDEC population projections for 1 July 2024; land area measured on the map's
                   provinces (Natural Earth) in an equal-area projection
    imf_2024.csv   IMF GDP by country in U.S. dollars (Argentina's total and the comparisons)
"""

import io
import re
import sys
import zipfile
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
CEPAL_XLSX = common.CACHE / "cepal_Jurisdiccion_52sectores.xlsx"
CEPAL_PAGE = "https://www.cepal.org/es/publicaciones/47900-desagregacion-provincial-valor-agregado-bruto-la-argentina-base-2004"
INDEC_POP = "https://www.indec.gob.ar/ftp/cuadros/poblacion/proyecciones_jurisdicciones_2022_2040_c1.xlsx"

# ISO 3166-2 code -> (name in CEPAL's table and in popgrid, INDEC code, name on the graphic, short label)
PROVINCES = {
    "C": ("Ciudad de Buenos Aires", "02", "Buenos Aires City", "Buenos Aires City"),
    "B": ("Buenos Aires", "06", "Buenos Aires Province", "Buenos Aires Province"),
    "K": ("Catamarca", "10", "Catamarca", "Catamarca"),
    "X": ("Córdoba", "14", "Córdoba", "Córdoba"),
    "W": ("Corrientes", "18", "Corrientes", "Corrientes"),
    "H": ("Chaco", "22", "Chaco", "Chaco"),
    "U": ("Chubut", "26", "Chubut", "Chubut"),
    "E": ("Entre Ríos", "30", "Entre Ríos", "Entre Ríos"),
    "P": ("Formosa", "34", "Formosa", "Formosa"),
    "Y": ("Jujuy", "38", "Jujuy", "Jujuy"),
    "L": ("La Pampa", "42", "La Pampa", "La Pampa"),
    "F": ("La Rioja", "46", "La Rioja", "La Rioja"),
    "M": ("Mendoza", "50", "Mendoza", "Mendoza"),
    "N": ("Misiones", "54", "Misiones", "Misiones"),
    "Q": ("Neuquén", "58", "Neuquén", "Neuquén"),
    "R": ("Río Negro", "62", "Río Negro", "Río Negro"),
    "A": ("Salta", "66", "Salta", "Salta"),
    "J": ("San Juan", "70", "San Juan", "San Juan"),
    "D": ("San Luis", "74", "San Luis", "San Luis"),
    "Z": ("Santa Cruz", "78", "Santa Cruz", "Santa Cruz"),
    "S": ("Santa Fe", "82", "Santa Fe", "Santa Fe"),
    "G": ("Santiago del Estero", "86", "Santiago del Estero", "Santiago del Estero"),
    "T": ("Tucumán", "90", "Tucumán", "Tucumán"),
    "V": ("Tierra del Fuego", "94", "Tierra del Fuego", "Tierra del Fuego"),
}
PATAGONIA = ["Q", "R", "U", "Z", "V"]   # Neuquén, Río Negro, Chubut, Santa Cruz, Tierra del Fuego


# DATA

def shapes():
    s = common.admin1("ARG")
    s["region_name"] = s.region_name.str.strip().map({v[0]: k for k, v in PROVINCES.items()})
    if s.region_name.isna().any() or set(s.region_name) != set(PROVINCES):
        raise SystemExit("popgrid's provinces differ from CEPAL's")
    return s


def _readable_xlsx(path):
    """INDEC's workbook has broken print-area names that stop openpyxl; drop them."""
    source, out = zipfile.ZipFile(path), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "xl/workbook.xml":
                data = re.sub(rb"<definedNames>.*?</definedNames>", b"", data, flags=re.S)
            target.writestr(item, data)
    out.seek(0)
    return out


def load_regions(refresh=False):
    """Each province's share of value added, GDP in euros, population and land area."""
    if not DATA_CSV.exists() or refresh:
        if not CEPAL_XLSX.exists():
            raise SystemExit(f"Download Jurisdiccion_52sectores.xlsx from {CEPAL_PAGE} into {CEPAL_XLSX}")
        table = pd.read_excel(CEPAL_XLSX, sheet_name="VABpb", header=None)
        header = next(i for i in range(len(table)) if str(table.iloc[i, 1]).strip() == "JURISDICCIÓN")
        col = next(c for c in table.columns if str(table.iloc[header, c]).startswith(str(YEAR)))
        body = table.iloc[header + 1:]
        vab = {str(n).strip(): float(v) for n, v in zip(body[1], body[col]) if pd.notna(n) and pd.notna(v)}
        book = pd.ExcelFile(_readable_xlsx(common.fetch("indec_proyecciones_2022_2040.xlsx", INDEC_POP)))
        pop = {}
        for sheet in book.sheet_names:
            if sheet[:2].isdigit():
                rows = pd.read_excel(book, sheet, header=None)
                pop[sheet[:2]] = int(rows[rows[0].astype(str).str.strip() == str(YEAR)].iloc[0, 1])
        land = common.equal_area_km2(shapes())
        rows = [dict(code=code, name=name, label=label, vab_2004_prices=round(vab[cepal] * 1e6),
                     pop=pop[indec], land_km2=round(land[code], 1))
                for code, (cepal, indec, name, label) in PROVINCES.items()]
        pd.DataFrame(rows).sort_values("vab_2004_prices", ascending=False).to_csv(DATA_CSV, index=False)
    table = pd.read_csv(DATA_CSV)
    table["share"] = table.vab_2004_prices / table.vab_2004_prices.sum()
    table["gdp"] = table.share * load_imf()["ARG"]
    table["per_person"] = table.gdp / table["pop"]
    return table.sort_values("gdp", ascending=False).reset_index(drop=True)


def build_grids(regions):
    return common.build_grids(shapes(), dict(zip(regions.code, regions.vab_2004_prices.astype(float))))


def load_imf(refresh=False):
    usd = common.load_imf(IMF_CSV, YEAR, refresh)
    return {code: v * 1e9 / USD_PER_EUR for code, v in usd.items()}


# FACTS: every number on the graphic, computed here and checked in check_claims()

LATAM = {"BRA", "MEX", "COL", "CHL", "PER", "ECU", "GTM", "CRI", "PAN", "URY", "BOL", "PRY", "SLV", "HND"}


def facts(regions, grids, refresh=False):
    r = regions.set_index("code")
    total = regions.gdp.sum()
    squares = Counter(cell[0] for landmass in grids["gdp"] for cell in landmass)
    imf = load_imf(refresh)
    average = total / regions["pop"].sum()
    land = regions.land_km2.sum()
    patagonia = regions[regions.code.isin(PATAGONIA)]
    per_person = regions.sort_values("per_person", ascending=False)
    heroes, used = {}, set()
    # Buenos Aires City first, so it gets the closest country; the Dominican Republic's name is too long
    for code in ["C", "B", "X", "S"]:
        gdp = r.gdp[code]
        codes = [c for c in common.bigger_than(gdp, imf, {"ARG", "DOM"}, k=6, pool=LATAM) if c not in used][:1]
        codes = codes or [c for c in common.bigger_than(gdp, imf, {"ARG", "DOM", "UKR"}, k=6) if c not in used][:1]
        used.update(codes)
        heroes[code] = codes
    return dict(
        total=total, square=total / 1000, squares=squares, imf=imf, average=average,
        city_share=r.share["C"], city_land=r.land_km2["C"] / land, ba_share=r.share[["B", "C"]].sum(),
        patagonia_land=patagonia.land_km2.sum() / land, patagonia_share=patagonia.share.sum(),
        top2=list(per_person.code[:2]), richest=per_person.iloc[0], second=per_person.iloc[1],
        heroes=heroes, r=r,
    )


def check_claims(regions, grids, F):
    r, imf, sq = F["r"], F["imf"], F["squares"]
    checks = {
        "23 provinces and the City": len(regions) == 24,
        "1,000 squares": sum(sq.values()) == 1000,
        "every province within one square of its share": all(abs(sq[x.code] - x.share * 1000) < 1 for x in regions.itertuples()),
        "every province gets a square": all(sq[x.code] > 0 for x in regions.itertuples()),
        "comparisons hold": all(r.gdp[code] > imf[c] for code, cs in F["heroes"].items() for c in cs),
        "the City beats Ecuador": F["heroes"]["C"] == ["ECU"],
        "a square is about €590 million": round(F["square"] / 1e7) == 59,
        "the City prints as 20% of GDP": round(F["city_share"] * 100) == 20,
        "the City prints as 0.01% of land": round(F["city_land"] * 1e4) == 1,
        "City and Province make over half": F["ba_share"] > 0.5 and round(F["ba_share"] * 100) == 52,
        "Patagonia prints as 28% of land": round(F["patagonia_land"] * 100) == 28,
        "Patagonia prints as 10% of GDP": round(F["patagonia_share"] * 100) == 10,
        "the City and Neuquén are highest per person": F["top2"] == ["C", "Q"],
        "colour scale: none below the low end": regions.per_person.min() >= PC_LOW,
        "colour scale: only the City and Neuquén above the high end": sorted(regions.per_person)[-3] <= PC_HIGH < F["second"].per_person,
        "the scale's middle is the average": abs(PC_MID - F["average"]) < 50,
    }
    common.check_claims(checks)


# DESIGN

INK = "#132A43"
MUTED = "#55667A"
CELESTE = "#2F7DBF"
# Argentina: the sun's gold below the national average, pale at it, the flag's sky blue above it
RAMP = ["#8A5A00", "#D4961C", "#F6CF73", "#F2EFE6", "#A9D0EE", "#4A9BD6", "#1D5E9C"]
PC_LOW, PC_MID, PC_HIGH = 4_000, 12_700, 30_000
S = common.Style(INK, MUTED, RAMP, PC_LOW, PC_HIGH, mid=PC_MID, currency="€")


def text_for(regions, F):
    money1 = lambda v: f"€{v / 1e12:.2f}T" if v >= 1e12 else f"€{v / 1e9:.0f}B"
    rich, second, names = F["richest"], F["second"], common.COMPARE_NAMES
    notes = {code: ["Bigger than " + " or ".join(names[c] for c in cs)] for code, cs in F["heroes"].items()}
    return dict(
        title="Argentina’s Economy",
        subtitle=f"Sized by {YEAR} GDP, Not Land",
        dek=[
            "Each square is 0.1% of Argentina’s GDP,",
            f"about €{F['square'] / 1e6:.0f} million. Buenos Aires City makes",
            f"{F['city_share'] * 100:.0f}% of it on {F['city_land'] * 100:.2f}% of the land. With the",
            f"province around it, {F['ba_share'] * 100:.0f}%.",
        ],
        legend_title=f"Color: GDP per person, {YEAR}",
        legend_low=f"€{PC_LOW / 1e3:.0f}K", legend_high=f"€{PC_HIGH / 1e3:.0f}K+",
        legend_mean=f"Argentina average €{F['average'] / 1e3:.1f}K", mean_value=F["average"],
        hero_notes=notes,
        magnifier=[],
        inset_title="The Same Provinces, Sized by Land",
        note=[
            "Patagonia (outlined) has",
            f"{F['patagonia_land'] * 100:.0f}% of the land, but",
            f"{F['patagonia_share'] * 100:.0f}% of the GDP",
        ],
        stats=[
            dict(big=f"{F['city_share'] * 100:.0f}%", note=["of Argentina’s GDP comes from", "Buenos Aires City, on", f"{F['city_land'] * 100:.2f}% of its land"], gap=114, note_width=200),
            dict(big=f"{F['ba_share'] * 100:.0f}%", note=["comes from the City and", "the Province of Buenos", "Aires together"], gap=114, note_width=170),
            dict(title="Highest GDP per person", note=[f"Buenos Aires City €{rich.per_person / 1e3:.0f}K,", f"Neuquén €{second.per_person / 1e3:.0f}K (Vaca Muerta)"], width=240),
        ],
        footer=[
            f"Source: CEPAL, provincial gross value added at 2004 prices ({YEAR} preliminary, update of March 2026), used for each province’s share; IMF World Economic",
            f"Outlook ({YEAR} GDP of Argentina and the comparisons, converted at the ECB’s {YEAR} average of ${USD_PER_EUR:.2f} per euro); INDEC population for 1 July {YEAR}. Shares at",
            f"constant prices follow output, not price changes. Squares are whole-number shares (largest remainder method) of Argentina’s GDP, {money1(F['total'])}.",
        ],
    )


CELL, MAP_X, MAP_Y, COL0, ROW0 = 15, 440, 236, -10, 20


def X(col):
    return MAP_X + (col - COL0) * CELL


def Y(row):
    """Top edge of a row."""
    return MAP_Y + (ROW0 - row) * CELL


INSET = dict(x=60, y=530, cell=6)


def outline(keys):
    """One outline around a group of provinces in the land inset."""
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
    width=1200, height=1480,
    header=dict(title_size=112, subtitle_y=168, dek=(26, 222), legend=(70, 370, 200)),
    map=dict(cell=CELL, x=MAP_X, y=MAP_Y, move={"V": (-3, 3)}),   # Tierra del Fuego, closer to the mainland
    labels={
        # West edge: names to the left of the map
        "Y": dict(at=(-2, 19), out=(MAP_X - 8, Y(19) + 9), anchor="end"),
        "K": dict(at=(-4, 12), out=(MAP_X - 8, Y(12) + 9), anchor="end"),
        "F": dict(at=(-6, 5), out=(MAP_X - 8, Y(5) + 9), anchor="end"),
        "J": dict(at=(-9, 1), out=(MAP_X - 8, Y(1) + 9), anchor="end"),
        "D": dict(at=(-7, -2), out=(MAP_X - 8, Y(-2) + 9), anchor="end"),
        "R": dict(at=(-8, -26), out=(MAP_X - 8, Y(-26) + 9), anchor="end"),
        # Patagonia's narrow south: names to the right
        "Z": dict(at=(-9, -40), out=(X(-6), Y(-40) + 9)),
        "V": dict(at=(-4, -48), out=(X(-1), Y(-48) + 9)),
        "P": dict(at=(5, 18), out=(X(9), Y(18) + 9)),
        "H": dict(rect=(4, 16, 7, 1), one_line=True),
        "W": dict(rect=(10, 11, 7, 1), one_line=True),
        "G": dict(n=9),
    },
    hero={"B": dict(name=20, value=40), "C": dict(name=20, value=40), "X": dict(name=15, value=24),
          "S": dict(name=15, value=24)},
    inset=dict(INSET, title=(60, 516, "start"), note=(60, 1060), note_size=21, note_leading=26,
               arrow="M64 1034C40 1000 60 975 104 962"),
    band=dict(y=1360, x=44, accent=CELESTE),
    footer_y=1396,
    extra=[outline(PATAGONIA)],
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
    common.cli(__doc__.split("\n")[1], HERE / "argentina-economy-by-gdp.png", run)
