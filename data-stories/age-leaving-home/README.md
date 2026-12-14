# Young Croatians leave their parents' home 10 years later than young Finns

![Young Croatians leave their parents' home 10 years later than young Finns](age-leaving-home.png)

A dumbbell chart of the estimated average age at which young people leave the parental household, for women and men, in the 27 EU countries and the EU as a whole, 2025.

Shared drawing code lives in [`../common.py`](../common.py).

## Method

- Eurostat estimates the age from the EU Labour Force Survey. It is an estimate, not a count of people moving out.
- The number on the right of each row is the average for women and men together, which sets the order.
- Malta is the only country where young women move out later than young men.

## Run it

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r ../requirements.txt
python make_chart.py            # rebuilds age-leaving-home.png from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

The script checks every claim on the chart against the data and stops if one no longer holds.

## Sources

- [Eurostat, yth_demo_030](https://ec.europa.eu/eurostat/databrowser/view/yth_demo_030/default/table): estimated average age of young people leaving the parental household, by sex

A snapshot of the figures is in `data.csv`.
