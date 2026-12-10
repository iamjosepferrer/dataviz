# The UK's Economy, Sized by 2024 GDP, Not Land

![The UK's Economy, Sized by 2024 GDP, Not Land](uk-economy-by-gdp.png)

A tiled map of the UK's 12 nations and regions (ITL1), with 1,000 squares, each one 0.1% of the UK's GDP (about €3.4 billion). Square count shows GDP, color shows GDP per person against the national average, in the flag's red and blue. A small land map of the same regions sits alongside for contrast, with Scotland outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- 2024 is the latest year of the ONS's regional accounts, released on 23 September 2026. Figures for 2025 are not expected before mid-2027.
- GDP is converted from pounds at the ECB's 2024 average of £0.8466 per euro. `data.csv` keeps both amounts.
- Land area is measured on the map's own regions in an equal-area projection.
- Extra-regional GDP is left out.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds uk-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [ONS, Regional gross domestic product: all ITL regions, 1998 to 2024](https://www.ons.gov.uk/economy/grossdomesticproductgdp/datasets/regionalgrossdomesticproductallnutslevelregions): GDP at current market prices (table 5) and resident population (table 6)
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2024 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2024 average euro reference rates for the pound and the dollar
- [Natural Earth](https://www.naturalearthdata.com/): region boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2024.csv`.
