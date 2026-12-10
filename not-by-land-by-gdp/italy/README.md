# Italy's Economy, Sized by 2024 GDP, Not Land

![Italy's Economy, Sized by 2024 GDP, Not Land](italy-economy-by-gdp.png)

A tiled map of Italy's 20 regions, with 1,000 squares, each one 0.1% of Italy's GDP (about €2.2 billion). Square count shows GDP, color shows GDP per person against the national average, in the flag's red and green. A small land map of the same regions sits alongside for contrast, with the South outlined.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- 2024 is the latest year with GDP for every region. ISTAT's preliminary estimate for 2025 covers only the five macro-areas; regional figures for 2025 are due in late December 2026.
- The South (the Mezzogiorno) is Abruzzo, Molise, Campania, Apulia, Basilicata, Calabria, Sicily and Sardinia.
- Trentino-Alto Adige adds up Eurostat's two autonomous provinces, Bolzano and Trento.
- Population is the average of Eurostat's counts on 1 January 2024 and 1 January 2025.
- Sicily is moved a little closer to Calabria on the GDP map. Extra-regional GDP is left out.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds italy-economy-by-gdp.png from the snapshot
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
