# Since 2015, house prices in Portugal have risen 164% while pay rose 60%

![Since 2015, house prices in Portugal have risen 164% while pay rose 60%](house-prices-vs-pay.png)

Small multiples for six euro countries from 2015 to 2025: the house price index against pay per employee, both indexed to 2015 = 100. The shaded gap is how far prices ran ahead of pay. Italy is the exception, where pay kept up.

Shared drawing code lives in [`../common.py`](../common.py).

## Method

- **House prices** are Eurostat's house price index for all dwellings, new and existing, annual average.
- **Pay** is compensation per employee in euros from the national accounts, which includes employer social contributions. It is indexed to 2015 here.
- Both series are nominal, before inflation, so they compare like with like.
- Only euro countries are shown: for other currencies, pay in euros also moves with the exchange rate.
- 2025 pay is provisional.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r ../requirements.txt
python make_chart.py            # rebuilds house-prices-vs-pay.png from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

The script checks every claim on the chart against the data and stops if one no longer holds.

## Sources

- [Eurostat, prc_hpi_a](https://ec.europa.eu/eurostat/databrowser/view/prc_hpi_a/default/table): house price index, annual data (2015 = 100)
- [Eurostat, nama_10_lp_ulc](https://ec.europa.eu/eurostat/databrowser/view/nama_10_lp_ulc/default/table): compensation per employee

A snapshot of the figures is in `data.csv`.
