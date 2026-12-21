# Colombia's Economy, Sized by 2025 GDP, Not Land

![Colombia's Economy, Sized by 2025 GDP, Not Land](colombia-economy-by-gdp.png)

A tiled map of Colombia's 32 departments and Bogotá, with 1,000 squares, each one 0.1% of Colombia's GDP (about €405 million). Square count shows each department's share, color shows GDP per person on a linear scale from €1.5K to €13.5K, with the national average (€7.6K) marked where it falls. A small land map of the same departments sits alongside for contrast, with the six Amazon departments outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- Each department's share comes from DANE's GDP by department at current prices, 2025 provisional. Euro amounts apply those shares to the IMF's 2025 GDP for Colombia.
- Population is the one behind DANE's own GDP per person (GDP divided by GDP per person).
- Bogotá is the Capital District, shown apart from Cundinamarca as in DANE's tables.
- The Amazon departments are DANE's Amazon region: Amazonas, Caquetá, Guainía, Guaviare, Putumayo and Vaupés. Guainía and Vaupés are each under 0.05% of GDP and get no square.
- Bogotá grows so large that it fills most of the south-east of the map, where the Amazon departments shrink to a handful of squares at the tip.
- popgrid leaves one square of Caquetá and one of Meta stranded; three squares change hands so both are in one piece, and every count stays the same.
- San Andrés is moved next to the mainland. Land area is measured on the map's own departments in an equal-area projection.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds colombia-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [DANE, Cuentas Nacionales Departamentales](https://www.dane.gov.co/index.php/estadisticas-por-tema/cuentas-nacionales/cuentas-nacionales-departamentales): GDP by department at current prices and GDP per person, 2025 provisional
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP of Colombia and the comparison
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): department boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2025.csv`.
