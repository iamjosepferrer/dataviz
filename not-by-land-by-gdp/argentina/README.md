# Argentina's Economy, Sized by 2024 GDP, Not Land

![Argentina's Economy, Sized by 2024 GDP, Not Land](argentina-economy-by-gdp.png)

A tiled map of Argentina's 23 provinces and the City of Buenos Aires, with 1,000 squares, each one 0.1% of Argentina's GDP (about €590 million). Square count shows each province's share, color shows GDP per person against the national average, in the sun's gold and the flag's sky blue. A small land map of the same provinces sits alongside for contrast, with Patagonia outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## How the shares are measured

Argentina has no official GDP by province. The closest source is CEPAL's estimate of each province's gross value added, made with Argentina's Ministry of Economy and updated to 2024 in March 2026. CEPAL publishes it only at constant 2004 prices, so each province's share follows how much it produces, not how its prices moved since 2004. Provinces whose prices rose faster than the average, oil-producing Neuquén for example, may be larger at current prices than this map shows.

Euro amounts apply each province's share to the IMF's 2024 GDP for Argentina, converted at the ECB's 2024 average dollar rate. The 0.06% of value added that CEPAL does not assign to any province is left out.

## Scope

- Patagonia is Neuquén, Río Negro, Chubut, Santa Cruz and Tierra del Fuego.
- Land area is measured on the map's own provinces in an equal-area projection. Tierra del Fuego covers its part of the island only, without the Antarctic sector or the islands Argentina claims.
- Tierra del Fuego is moved closer to the mainland on the GDP map.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds argentina-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # rebuilds data.csv from the sources
```

CEPAL's website blocks automated downloads, so before `--refresh`, download `Jurisdiccion_52sectores.xlsx` from the [publication page](https://www.cepal.org/es/publicaciones/47900-desagregacion-provincial-valor-agregado-bruto-la-argentina-base-2004) into `../.cache/cepal_Jurisdiccion_52sectores.xlsx`.

The script checks every claim on the graphic against the data and stops if one no longer holds.

## Sources

- [CEPAL, Desagregación provincial del valor agregado bruto de la Argentina, base 2004](https://www.cepal.org/es/publicaciones/47900-desagregacion-provincial-valor-agregado-bruto-la-argentina-base-2004): gross value added by province, 2024 preliminary (sheet VABpb)
- [INDEC, population estimates and projections by jurisdiction, 2022 to 2040](https://www.indec.gob.ar/ftp/cuadros/poblacion/proyecciones_jurisdicciones_2022_2040_c1.xlsx): population on 1 July 2024
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2024 GDP of Argentina and of the comparison countries
- [ECB](https://data.ecb.europa.eu/): 2024 average euro reference rate for the dollar
- [Natural Earth](https://www.naturalearthdata.com/): province boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2024.csv`.
