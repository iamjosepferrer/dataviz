# Mexico's Economy, Sized by 2025 GDP, Not Land

![Mexico's Economy, Sized by 2025 GDP, Not Land](mexico-economy-by-gdp.png)

A tiled map of Mexico's 31 states and Mexico City, with 1,000 squares, each one 0.1% of Mexico's GDP (about €1.7 billion). Square count shows GDP, color shows GDP per person against the national average, in the flag's red and green. A small land map of the same states sits alongside for contrast, with Chihuahua outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- INEGI's GDP by state at current prices, 2025 preliminary, published on 7 December 2026. The states add up to the national total, taxes on products included.
- GDP is converted from pesos at the ECB's 2025 average of 21.67 pesos per euro. `data.csv` keeps both amounts.
- Population is CONAPO's mid-year projection for 2025.
- Land area is measured on the map's own states in an equal-area projection.
- popgrid leaves the Baja California peninsula floating off Sonora. The script moves it to meet Sonora in the north, as it does on land; no square changes state.
- Campeche's high GDP per person reflects offshore oil, not what its residents earn.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds mexico-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [INEGI, Producto Interno Bruto por Entidad Federativa](https://www.inegi.org.mx/programas/pibent/2018/): GDP at current prices by state, 2025 preliminary
- [CONAPO, population projections 2020 to 2070](http://conapo.segob.gob.mx/work/models/CONAPO/Datos_Abiertos/pry23/00_Pob_Mitad_1950_2070.csv): mid-year population by state, 2025
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rates for the peso and the dollar
- [Natural Earth](https://www.naturalearthdata.com/): state boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2025.csv`.
