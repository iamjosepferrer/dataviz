# Greeks work 48% more hours than Germans and produce 56% less per hour

![Greeks work 48% more hours than Germans and produce 56% less per hour](hours-vs-output.png)

A scatter of the 27 EU countries in 2025: hours worked per person employed against GDP per hour worked. Countries that work longer hours tend to produce less in each one. Square format (1080 x 1080).

Shared drawing code lives in [`../common.py`](../common.py).

## Method

- **Hours** are total hours worked divided by people employed, from the national accounts. Countries with more part-time work, like Germany and the Netherlands, show fewer hours per person for that reason too.
- **GDP per hour** is GDP in purchasing power standards (PPS) divided by hours worked. PPS take out differences in price levels, so a PPS is roughly a euro at EU-average prices.
- **Ireland** is drawn above the axis with its value. Its GDP is inflated by the profits of multinationals booked there, so it is a poor measure of what Irish workers produce.
- 2025 figures are provisional.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r ../requirements.txt
python make_chart.py            # rebuilds hours-vs-output.png from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

The script checks every claim on the chart against the data and stops if one no longer holds.

## Sources

- [Eurostat, nama_10_a10_e](https://ec.europa.eu/eurostat/databrowser/view/nama_10_a10_e/default/table): hours worked and people employed, total economy
- [Eurostat, nama_10_gdp](https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table): GDP at current prices in PPS (EU27 2020)

A snapshot of the figures is in `data.csv`.
