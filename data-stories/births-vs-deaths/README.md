# The EU has had more deaths than births every year since 2012

![The EU has had more deaths than births every year since 2012](births-vs-deaths.png)

Live births and deaths per year in the 27 EU countries, counted within today's borders, from 1961 to 2025. Deaths first outnumbered births in 2012 and have every year since. In 2025 the gap was 1.35 million.

Shared drawing code lives in [`../common.py`](../common.py).

## Method

- EU27 (2020) is the EU of today, back-calculated by Eurostat for every year, so the series is not affected by enlargements.
- The y axis starts at 3 million to show the crossing clearly. Births peaked at 6.8 million in 1964, almost twice the 3.5 million of 2025.
- The 2020 to 2022 spike in deaths is the COVID-19 pandemic.
- 2025 figures are provisional.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r ../requirements.txt
python make_chart.py            # rebuilds births-vs-deaths.png from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

The script checks every claim on the chart against the data and stops if one no longer holds.

## Sources

- [Eurostat, demo_gind](https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table): population change, demographic balance and crude rates (live births, deaths)

A snapshot of the figures is in `data.csv`.
