# The Netherlands' Economy, Sized by 2025 GDP, Not Land

![The Netherlands' Economy, Sized by 2025 GDP, Not Land](netherlands-economy-by-gdp.png)

A tiled map of the 12 provinces of the Netherlands, with 1,000 squares, each one 0.1% of their combined GDP (about €1.2 billion). Square count shows GDP, color shows GDP per person. A small land map of the same provinces sits alongside for contrast. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- GDP for 2025 is CBS's preliminary estimate, published on 4 December 2026. CBS will revise it in December 2027.
- Population is GDP divided by CBS's GDP per inhabitant, so both come from the same source.
- Extra-regional GDP and the Caribbean Netherlands are left out.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds netherlands-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [CBS, Regionale kerncijfers; nationale rekeningen (85924NED)](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85924NED/table): GDP at market prices and GDP per inhabitant by province, 2025 (preliminary)
- [Eurostat, reg_area3](https://ec.europa.eu/eurostat/databrowser/view/reg_area3/default/table): land area of each province
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rate

Snapshots of the figures are in `data.csv` and the `imf_*.csv` file.
