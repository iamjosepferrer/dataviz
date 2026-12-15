# Data stories

One finding, one chart. Short data stories made for LinkedIn and X, on charts other than maps: scatter plots, dumbbells, small multiples and lines. They share the look of my [#30DayMapChallenge](https://github.com/iamjosepferrer/30daymapchallenge) maps: Oat background, Gabarito, one handwritten note per chart.

| | |
|---|---|
| [![Greeks work 48% more hours than Germans and produce 56% less per hour](hours-vs-output/hours-vs-output.png)](hours-vs-output) | **[Hours worked vs output per hour](hours-vs-output)**<br>Greeks work 48% more hours than Germans and produce 56% less per hour. 27 EU countries, 2025. |
| [![Young Croatians leave their parents' home 10 years later than young Finns](age-leaving-home/age-leaving-home.png)](age-leaving-home) | **[Age at leaving the parental home](age-leaving-home)**<br>Young Croatians leave their parents' home 10 years later than young Finns. 27 EU countries, 2025. |
| [![Since 2010, young Lithuanians leave home 4 years earlier and young Greeks 2.6 years later, while the EU average barely moved](leaving-home-since-2010/leaving-home-since-2010.png)](leaving-home-since-2010) | **[Leaving home since 2010](leaving-home-since-2010)**<br>Since 2010, young Lithuanians leave home 4 years earlier and young Greeks 2.6 years later, while the EU average barely moved. 2010, 2017 and 2025. |
| [![Since 2015, house prices in Portugal have risen 164% while pay rose 60%](house-prices-vs-pay/house-prices-vs-pay.png)](house-prices-vs-pay) | **[House prices vs pay](house-prices-vs-pay)**<br>Since 2015, house prices in Portugal have risen 164% while pay rose 60%. Six euro countries, 2015 to 2025. |
| [![The EU has had more deaths than births every year since 2012](births-vs-deaths/births-vs-deaths.png)](births-vs-deaths) | **[Births vs deaths in the EU](births-vs-deaths)**<br>The EU has had more deaths than births every year since 2012. 1961 to 2025. |

## How it is built

- `common.py` holds what every story shares: the Eurostat download, the data snapshot, fonts, the header (headline, dek, byline), the footer, the handwritten note and arrow, and the PNG export through headless Chrome.
- Each folder has its own `make_chart.py` with what is really its own: where the data comes from, the claims it checks and the chart itself.
- Every number on a chart is computed from the data, and `check_claims()` stops the build if a sentence stops being true.
- Each folder keeps a `data.csv` snapshot of exactly what it plots, so the numbers can be checked without running anything.

To add a story, copy the folder closest to it, change `download()`, the claims and the drawing, and add a row above.

## Run any of them

Needs Python and an installed Chrome, Chromium or Edge, which renders the PNG.

```bash
pip install -r requirements.txt
cd hours-vs-output
python make_chart.py            # rebuilds the PNG from data.csv
python make_chart.py --refresh  # downloads current figures from Eurostat first
```

After `--refresh`, revised figures can make a claim fail. Then the headline needs updating too.
