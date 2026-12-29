# Should Sri Lanka grow rice on one-third less land?

A data-driven analysis of rice cultivation in Sri Lanka. The project asks whether Sri Lanka could cut its paddy area by one-third and use the released land for more profitable activities, or whether it should keep the current area and raise revenue through value-added rice products and by-products (straw, husk, bran).

> Status: **Data cleaning and exploration are complete.** I found that the official data listed production for 22 Maha seasons against the wrong districts, and corrected 439 values. First result: cutting one-third of the paddy land would reduce production by 25 to 33%, even though the country already uses more rice than it grows. Next is the value of straw, husk and bran.s

## Research questions

1. **Food security:** at two-thirds of today's paddy area and projected yields, does production still meet national consumption?
2. **Profitability:** which districts and seasons earn the least per hectare from paddy, and which alternatives earn more?
3. **Value addition:** how much extra revenue could by-products and value-added products add per hectare?

## Scenarios compared

| Scenario | Description |
| --- | --- |
| A. Status quo | Current paddy area and practices |
| B. Reduce by one-third | Release the lowest-profit district clusters for alternative crops or activities |
| C. Keep area, add value | Current area plus revenue from straw, husk, bran and value-added rice products |

## Methods

Descriptive analytics, statistical tests (ANOVA, Mann-Kendall, regression), machine learning (Random Forest / XGBoost with SHAP, time-series forecasting), pattern recognition (clustering, PCA, anomaly detection) and Monte Carlo scenario simulation.

## Repository layout

```
data/raw/          original downloads, never edited
data/processed/    tidy CSVs used by the notebooks
notebooks/         01 to 07, one per analysis stage
src/               reusable download, cleaning and plotting code
reports/figures/   exported charts
report/            final report (IEEE references)
app/               Flask web app (planned)
```

## Reproduce

```bash
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m src.components.data_ingestion --skip-download
```

Some sources (Department of Census and Statistics paddy tables, HARTI price bulletins) must be downloaded by hand; see `data/README.md`.

## Data sources

See [`data/README.md`](data/README.md) for every source, its licence and the data dictionary.

## License

Code: MIT. Report and figures: CC BY 4.0.
