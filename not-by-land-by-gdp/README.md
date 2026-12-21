# Not by land, by GDP

Tiled maps that size each region by its GDP instead of its land, built with [popgrid](https://github.com/databites-tech/popgrid). Every square is 0.1% of the area's GDP, color shows GDP per person, and a small land map sits alongside for contrast.

One spin-off uses the same grid for votes: [Spain's Congress](spain-seats) gives each province one square per seat.

| | |
|---|---|
| [![The U.S. Economy](usa/us-economy-by-gdp.png)](usa) | **[The U.S. Economy](usa)**<br>50 states and D.C., 2025, in dollars. |
| [![Europe's Economy](europe/europe-economy-by-gdp.png)](europe) | **[Europe's Economy](europe)**<br>40 European countries, 2025. |
| [![Spain's Economy](spain/spain-economy-by-gdp.png)](spain) | **[Spain's Economy](spain)**<br>17 autonomous communities, Ceuta and Melilla, 2025. |
| [![Spain's Congress](spain-seats/spain-seats-2026.png)](spain-seats) | **[Spain's Congress](spain-seats)**<br>52 constituencies, one square per seat, general election of 29 November 2026. |
| [![Catalonia's Economy](catalonia/catalonia-economy-by-gdp.png)](catalonia) | **[Catalonia's Economy](catalonia)**<br>42 comarques and Aran, 2023. |
| [![The Netherlands' Economy](netherlands/netherlands-economy-by-gdp.png)](netherlands) | **[The Netherlands' Economy](netherlands)**<br>12 provinces, 2025. |
| [![Mainland China's Economy](china/china-economy-by-gdp.png)](china) | **[Mainland China's Economy](china)**<br>31 provinces, 2024. |
| [![Brazil's Economy](brazil/brazil-economy-by-gdp.png)](brazil) | **[Brazil's Economy](brazil)**<br>26 states and the Federal District, 2024. |
| [![Germany's Economy](germany/germany-economy-by-gdp.png)](germany) | **[Germany's Economy](germany)**<br>16 states, 2025. |
| [![France's Economy](france/france-economy-by-gdp.png)](france) | **[France's Economy](france)**<br>13 regions in Europe and 5 overseas, 2024. |
| [![Argentina's Economy](argentina/argentina-economy-by-gdp.png)](argentina) | **[Argentina's Economy](argentina)**<br>23 provinces and the City of Buenos Aires, 2024, from CEPAL's provincial estimates. |
| [![The UK's Economy](uk/uk-economy-by-gdp.png)](uk) | **[The UK's Economy](uk)**<br>12 nations and regions, 2024. |
| [![Italy's Economy](italy/italy-economy-by-gdp.png)](italy) | **[Italy's Economy](italy)**<br>20 regions, 2024. |
| [![Portugal's Economy](portugal/portugal-economy-by-gdp.png)](portugal) | **[Portugal's Economy](portugal)**<br>9 regions, with the Azores and Madeira, 2024. |
| [![Mexico's Economy](mexico/mexico-economy-by-gdp.png)](mexico) | **[Mexico's Economy](mexico)**<br>31 states and Mexico City, 2025. |
| [![Peru's Economy](peru/peru-economy-by-gdp.png)](peru) | **[Peru's Economy](peru)**<br>24 departments and Callao, 2025, from INEI's value added by department. |
| [![Colombia's Economy](colombia/colombia-economy-by-gdp.png)](colombia) | **[Colombia's Economy](colombia)**<br>32 departments and Bogotá, 2025. |
| [![Chile's Economy](chile/chile-economy-by-gdp.png)](chile) | **[Chile's Economy](chile)**<br>16 regions, 2025. |

## How it is built

- `common.py` holds everything the posters share: downloads, fonts, the popgrid grid, colour, SVG drawing, the magnifier, the land inset, the PNG export, and `GridPoster`, the page builder used by every poster after the first two.
- Each folder has its own `make_map.py` with what is really its own: where the data comes from, the claims it checks, and where the labels go.
- Custom values go into popgrid through its public `PopGrid.from_geodataframe(weight_col=...)`; popgrid stays pinned at 0.7.1.
- Every number on a poster is computed from the data, and `check_claims()` stops the build if a sentence stops being true.

To add a country, copy the folder closest to it: `netherlands` for a European country on Eurostat data, `china` for any country on OECD regional data, `catalonia` for custom boundaries. Then set its regions, story and label positions.

## Run any of them

```bash
pip install -r requirements.txt
cd spain && python make_map.py
```

The two Spain posters also come in Spanish: add `--lang es` (output ends in `-es.png`).
