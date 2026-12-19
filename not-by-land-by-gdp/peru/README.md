# Peru's Economy, Sized by 2025 GDP, Not Land

![Peru's Economy, Sized by 2025 GDP, Not Land](peru-economy-by-gdp.png)

A tiled map of Peru's 24 departments and Callao, with 1,000 squares, each one 0.1% of Peru's GDP (about €300 million). Square count shows each department's share, color shows output per person on a linear scale from €4K to €20K, with the national average (€8.8K) marked where it falls. A small land map of the same departments sits alongside for contrast, with the three Amazon departments (Loreto, Ucayali and Madre de Dios) outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- INEI publishes gross value added by department; taxes on products are not split by department. Each department's share comes from that value added at current prices (2025 estimate, published on 30 June 2026), and euro amounts apply those shares to the IMF's 2025 GDP for Peru.
- Lima is the whole department (the province of Lima and the rest). Callao is shown apart, as in INEI's tables. INEI's own "Lima" row adds the two together.
- Population is INEI's estimate for 30 June 2025.
- Land area is measured on the map's own departments in an equal-area projection.
- Moquegua's and Apurímac's high figures per person reflect copper mining, not what their residents earn.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds peru-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [INEI, Producto Bruto Interno por Departamentos](https://www.inei.gob.pe/estadisticas/indice-tematico/producto-bruto-interno-por-departamentos-9089/): gross value added at current prices, 2025 estimate
- [INEI, population estimates](https://www.inei.gob.pe/estadisticas/indice-tematico/poblacion-y-vivienda/): population by department for 30 June 2025
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2025 GDP of Peru and the comparison
- [ECB](https://data.ecb.europa.eu/): 2025 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): department boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2025.csv`.
