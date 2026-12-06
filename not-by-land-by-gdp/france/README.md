# France's Economy, Sized by 2024 GDP, Not Land

![France's Economy, Sized by 2024 GDP, Not Land](france-economy-by-gdp.png)

A tiled map of France's 18 regions, 13 in Europe and 5 overseas, with 1,000 squares, each one 0.1% of France's GDP (about €2.9 billion). Square count shows GDP, color shows GDP per person against the national average, red below it and blue above it. A small land map of the same regions sits alongside for contrast, with French Guiana outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- The 18 regions are the 13 regions of mainland France and Corsica, plus Guadeloupe, Martinique, French Guiana, Réunion and Mayotte. France's other overseas territories, such as New Caledonia and French Polynesia, are not regions and are not in Eurostat's regional accounts.
- The overseas regions are moved next to mainland France on both maps.
- Population is the average of Eurostat's counts on 1 January 2024 and 1 January 2025. Eurostat's own average population for 2024 gives Nouvelle-Aquitaine and Occitanie the same figure, which looks like an error.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds france-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [Eurostat, nama_10r_2gdp](https://ec.europa.eu/eurostat/databrowser/view/nama_10r_2gdp/default/table): GDP at current prices by region, 2024
- [Eurostat, demo_r_pjanaggr3](https://ec.europa.eu/eurostat/databrowser/view/demo_r_pjanaggr3/default/table): population on 1 January
- [Eurostat, reg_area3](https://ec.europa.eu/eurostat/databrowser/view/reg_area3/default/table): land area of each region
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2024 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2024 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): region boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2024.csv`.
