# Since 2010, young Lithuanians leave home 4 years earlier and young Greeks 2.6 years later, while the EU average barely moved

![Since 2010, young Lithuanians leave home 4 years earlier and young Greeks 2.6 years later, while the EU average barely moved](leaving-home-since-2010.png)

A follow-up to [age-leaving-home](../age-leaving-home): a slope chart of the estimated average age at which young people leave the parental household in 2010, 2017 and 2025, for the 27 EU countries and the EU as a whole.

The EU average barely moved, from 26.5 to 26.3. In most eastern countries young people now leave earlier, Lithuania most of all (26.8 to 22.7). In Greece (28.3 to 30.9) and Spain (28.4 to 30.2) they leave later.

Shared drawing code lives in [`../common.py`](../common.py).

## Method

- **Years:** 2010 is the first year with data for all 27 EU countries, 2025 the latest, and 2017 the midpoint.
- **Age:** Eurostat's estimate from the EU Labour Force Survey, women and men together.
- **Break in 2021:** Eurostat flags a break in the series in 2021 for every country, when the Labour Force Survey changed method, and in 2017 for Belgium and Ireland. Lithuania was already falling, and Greece and Spain rising, between 2010 and 2020, and the script checks it. Greece's rise includes a one-year jump in 2021, so the headline uses Lithuania, whose fall is gradual.
- **Colours:** Lithuania in blue, Greece in apricot, Spain in sage, the EU average in ink. The other 24 countries are grey and unlabelled; `data.csv` has every country and year from 2010 to 2025. Label text for Greece and Spain is a darker shade of their line colour, so it reaches 4.5:1 contrast on the background.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r ../requirements.txt
python make_chart.py            # rebuilds leaving-home-since-2010.png from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

The script checks every claim on the chart against the data and stops if one no longer holds.

## Sources

- [Eurostat, yth_demo_030](https://ec.europa.eu/eurostat/databrowser/view/yth_demo_030/default/table): estimated average age of young people leaving the parental household, by sex

A snapshot of the figures is in `data.csv`.
