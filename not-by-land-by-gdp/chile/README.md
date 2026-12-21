# Chile's Economy, Sized by 2025 GDP, Not Land

![Chile's Economy, Sized by 2025 GDP, Not Land](chile-economy-by-gdp.png)

A tiled map of Chile's 16 regions, with 1,000 squares, each one 0.1% of Chile's GDP (about €316 million). Square count shows each region's share, color shows GDP per person on a linear scale from €8K to €36K, with the national average (€15.8K) marked where it falls. The land map of the same regions stands next to it at the same height, with Aysén and Magallanes outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- Each region's share comes from the Banco Central de Chile's GDP by region at current prices, 2025. Its extra-regional part (taxes and what cannot be placed in a region) is left out. Euro amounts apply the shares to the IMF's 2025 GDP for Chile.
- Population is INE's projection for 30 June 2025 (base 2024, regional results published in November 2026).
- Chile is a strip a few squares wide, so the poster is taller than the rest of the series and most names sit beside the map.
- popgrid leaves Aysén and Magallanes apart from the rest. Aysén is set under Los Lagos, and Magallanes's ten squares are redrawn as one block under Aysén. No square changes region.
- Antofagasta, at €59K per person from copper and lithium mining, is above the color scale and shown at its top.
- Easter Island and the Juan Fernández Islands are left out of the land map. Land area is measured on the map's own regions in an equal-area projection.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds chile-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [Banco Central de Chile, GDP by region at current prices](https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/CCNN2018_PIB_REGIONAL_N): 2025
- [INE, Estimaciones y Proyecciones de Población, base 2024](https://www.ine.gob.cl/estadisticas-por-tema/demografia-y-poblacion/estimaciones-y-proyecciones-de-poblacion): population by region for 30 June 2025
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP of Chile and the comparison
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): region boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2025.csv`.
