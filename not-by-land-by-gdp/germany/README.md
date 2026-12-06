# Germany's Economy, Sized by 2025 GDP, Not Land

![Germany's Economy, Sized by 2025 GDP, Not Land](germany-economy-by-gdp.png)

A tiled map of Germany's 16 states, with 1,000 squares, each one 0.1% of Germany's GDP (about €4.5 billion). Square count shows GDP, color shows GDP per person against the national average, in the flag's gold and red. A small land map of the same states sits alongside for contrast, with the five eastern states outlined.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- GDP and residents by state come from the regional accounts of the statistical offices of the federation and the states (VGRdL), 2025, as calculated in March 2026.
- The five eastern states are Brandenburg, Mecklenburg-Vorpommern, Saxony, Saxony-Anhalt and Thuringia. Berlin is counted on its own.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds germany-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [VGRdL, Bruttoinlandsprodukt, Bruttowertschöpfung in den Ländern 1991 bis 2025](https://www.statistikportal.de/de/vgrdl/ergebnisse-laenderebene/bruttoinlandsprodukt-bruttowertschoepfung): GDP at current prices (table 1.1) and residents (table 13) by state
- [Eurostat, reg_area3](https://ec.europa.eu/eurostat/databrowser/view/reg_area3/default/table): land area of each state
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): state boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2025.csv`.
