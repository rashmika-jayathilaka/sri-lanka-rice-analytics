# Data

All raw files live in `data/raw/<source>/` and are never edited. Cleaned, tidy tables go to `data/processed/`.

## Sources

| ID | Dataset | Source | How to get it | Status |
| --- | --- | --- | --- | --- |
| D1 | Paddy statistics by district and season (sown and harvested extent, yield, production) | Department of Census and Statistics (DCS), https://www.statistics.gov.lk , Agriculture > Paddy statistics | `python src/download_data.py` (8 Excel files: sown extent, harvested extent, yield, production x Maha/Yala, 1979 to 2025), then `python src/parse_dcs.py` | Done |
| D2 | Cost of cultivation and farm-gate prices (paddy and other field crops) | DCS / Department of Agriculture cost of cultivation reports; HARTI price bulletins, https://www.harti.gov.lk | Manual into `raw/dcs/` and `raw/byproducts/` | To do |
| D3 | National production, area, yield and producer prices for rice and alternative crops; food balance (consumption, imports) | FAOSTAT, https://www.fao.org/faostat | `python src/download_data.py` | Done |
| D4a | Macro and agriculture indicators (CPI, population, fertiliser use, cereal yield, agriculture share of GDP) | World Bank Open Data, https://data.worldbank.org | `python src/download_data.py` | Done |
| D4b | Seasonal rainfall and temperature | Department of Meteorology, https://www.meteo.gov.lk | Manual into `raw/climate/` | To do |
| D5 | By-product coefficients and prices (straw, husk, bran, rice bran oil) | Peer-reviewed papers, IRRI, local market reports | Manual, cite each in `raw/byproducts/sources.md` | To do |

## Data dictionary (processed tables)

Filled in as each processed table is built.

| Table | Column | Type | Unit | Description |
| --- | --- | --- | --- | --- |
| paddy_district_season | season | str | | Maha (Oct to Mar) or Yala (Apr to Sep) |
| paddy_district_season | year | int | | Harvest year; Maha 2023/2024 is 2024 |
| paddy_district_season | district | str | | District name, standardised; also Mahaweli H, Udawalawe and Highland Paddy (administrative zones) and Sri Lanka (national total) |
| paddy_district_season | irrigation | str | | Major, Minor, Rainfed or Total |
| paddy_district_season | sown_ha | float | ha | Sown extent |
| paddy_district_season | harvested_ha | float | ha | Harvested extent |
| paddy_district_season | yield_kg_ha | float | kg/ha | Average yield as reported by DCS |
| paddy_district_season | production_t | float | t | Paddy production; DCS reports district totals only, so filled on Total rows |
| paddy_district_season | is_national_total | bool | | True for the Sri Lanka row; drop before district analysis |

Known quirks: DCS production divided by harvested extent comes out about 10% below the reported yield, because DCS computes production on net extent (excluding bunds). Keep the reported yield for yield analysis. The latest Maha (2025/2026) has extent and yield but no production yet.

Raw FAOSTAT files: `faostat_production.csv` (area, production, yield for rice and 11 alternative crops, 1961 to 2024), `faostat_producer_prices.csv` (to 2025), `faostat_food_balance.csv` (supply, imports, food use). World Bank: 9 indicators in long and wide form.
