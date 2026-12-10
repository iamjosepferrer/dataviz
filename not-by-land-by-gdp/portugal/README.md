# Portugal's Economy, Sized by 2024 GDP, Not Land

![Portugal's Economy, Sized by 2024 GDP, Not Land](portugal-economy-by-gdp.png)

A tiled map of Portugal's 9 regions, with 1,000 squares, each one 0.1% of Portugal's GDP (about €290 million). Square count shows GDP, color shows GDP per person against the national average, in the flag's red and green. A small land map of the same regions sits alongside for contrast, with the Alentejo outlined.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- The regions are Eurostat's NUTS 2024 version, which splits the old Lisbon region into Greater Lisbon and the Setúbal Peninsula and creates Oeste e Vale do Tejo. Boundaries come from Eurostat's GISCO, because Natural Earth's districts do not follow these regions.
- 2024 is the latest year in Eurostat's regional accounts. Statistics Portugal usually publishes the regions' 2025 figures in mid-December.
- Population is the average of Eurostat's counts on 1 January 2024 and 1 January 2025. Eurostat's own average population for Portugal predates the revision for recent immigration.
- The Azores and Madeira are moved next to the mainland on both maps. Extra-regional GDP is left out.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds portugal-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [Eurostat, nama_10r_2gdp](https://ec.europa.eu/eurostat/databrowser/view/nama_10r_2gdp/default/table): GDP at current prices by region, 2024
- [Eurostat, demo_r_pjanaggr3](https://ec.europa.eu/eurostat/databrowser/view/demo_r_pjanaggr3/default/table): population on 1 January
- [Eurostat, reg_area3](https://ec.europa.eu/eurostat/databrowser/view/reg_area3/default/table): land area of each region
- [Eurostat GISCO, NUTS 2024](https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics): region boundaries
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2024 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2024 average euro reference rate for the dollar

Snapshots of the figures are in `data.csv` and `imf_2024.csv`.
