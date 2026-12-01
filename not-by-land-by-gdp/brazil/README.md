# Brazil's Economy, Sized by 2024 GDP, Not Land

![Brazil's Economy, Sized by 2024 GDP, Not Land](brazil-economy-by-gdp.png)

A tiled map of Brazil's 26 states and the Federal District, with 1,000 squares, each one 0.1% of Brazil's GDP (about €2 billion). Square count shows GDP, color shows GDP per person against the national average, in the flag's gold and green. A small land map of the same states sits alongside for contrast, with the North outlined. Amounts are in euros.

The squares come from [popgrid](https://github.com/databites-tech/popgrid). Shared drawing code lives in [`../common.py`](../common.py).

## Scope

- GDP by state comes from IBGE's regional accounts for 2024, published in November 2026.
- The North is IBGE's Norte region: Acre, Amapá, Amazonas, Pará, Rondônia, Roraima and Tocantins.
- Offshore islands are left out of the land inset, where they would show as single squares far out at sea.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
python make_map.py            # rebuilds brazil-economy-by-gdp.png from the snapshot
python make_map.py --refresh  # downloads current figures first
```

The script checks every claim on the graphic against the data and stops if one no longer holds. Revised figures can trigger this after `--refresh`.

## Sources

- [IBGE, Contas Regionais 2024](https://ftp.ibge.gov.br/Contas_Regionais/2024/): GDP by state in current reais (Especiais, table 1)
- [IBGE population estimates](https://sidra.ibge.gov.br/tabela/6579): resident population on 1 July 2024
- [IBGE territorial meshes](https://servicodados.ibge.gov.br/api/docs/malhas): land area of each state
- [IMF World Economic Outlook](https://www.imf.org/en/publications/weo): 2024 GDP by country, for the comparisons
- [ECB](https://data.ecb.europa.eu/): 2024 average euro reference rates for the real and the dollar
- [Natural Earth](https://www.naturalearthdata.com/): state boundaries, through popgrid

Snapshots of the figures are in `data.csv` and `imf_2024.csv`.
