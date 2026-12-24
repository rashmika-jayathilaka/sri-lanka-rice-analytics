"""Phase 0 / data ingestion: download the raw data and build the tidy DCS paddy table.

Run the data pipeline (download -> parse) with:
    python -m src.components.data_ingestion
Add --skip-download to rebuild from the files already in data/raw/.
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import requests

from src.exception import CustomException
from src.logger import logging

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
COUNTRY = "Sri Lanka"
ISO3 = "LKA"

FAOSTAT_BULK = "https://bulks-faostat.fao.org/production/{name}.zip"
FAOSTAT_TABLES = {
    # file stem in the bulk zip -> output name
    "Production_Crops_Livestock_E_All_Data_(Normalized)": "faostat_production.csv",
    "Prices_E_All_Data_(Normalized)": "faostat_producer_prices.csv",
    "FoodBalanceSheets_E_All_Data_(Normalized)": "faostat_food_balance.csv",
}
# Rice plus candidate alternative crops for released paddy land
FAOSTAT_ITEMS = [
    "Rice", "Rice, paddy", "Rice and products", "Maize (corn)", "Maize", "Onions and shallots, dry (excluding dehydrated)",
    "Chillies and peppers, dry (Capsicum spp., Pimenta spp.), raw", "Chillies and peppers, green (Capsicum spp. and Pimenta spp.)",
    "Mung beans", "Soya beans", "Groundnuts, excluding shelled", "Sesame seed", "Potatoes", "Raw milk of cattle",
    "Bananas", "Cassava, fresh", "Sweet potatoes", "Cowpeas, dry", "Millet",
]

WB_INDICATORS = {
    "FP.CPI.TOTL": "cpi_2010_100",
    "SP.POP.TOTL": "population",
    "AG.YLD.CREL.KG": "cereal_yield_kg_ha",
    "AG.LND.CREL.HA": "cereal_land_ha",
    "AG.CON.FERT.ZS": "fertiliser_kg_per_ha_arable",
    "NV.AGR.TOTL.ZS": "agri_value_added_pct_gdp",
    "SL.AGR.EMPL.ZS": "agri_employment_pct",
    "AG.LND.ARBL.HA": "arable_land_ha",
    "PA.NUS.FCRF": "lkr_per_usd",
}


def download_faostat() -> None:
    out_dir = RAW / "faostat"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stem, out_name in FAOSTAT_TABLES.items():
        url = FAOSTAT_BULK.format(name=stem)
        print(f"FAOSTAT: {url}")
        resp = requests.get(url, timeout=300)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            csv_name = next(n for n in zf.namelist() if n.endswith(".csv") and "Normalized" in n)
            with zf.open(csv_name) as fh:
                df = pd.read_csv(fh, encoding="latin-1", low_memory=False)
        df = df[df["Area"] == COUNTRY]
        if out_name != "faostat_food_balance.csv":
            df = df[df["Item"].isin(FAOSTAT_ITEMS)]
        df.to_csv(out_dir / out_name, index=False)
        print(f"  saved {len(df):,} rows -> {out_dir / out_name}")


def download_worldbank() -> None:
    out_dir = RAW / "worldbank"
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for code, name in WB_INDICATORS.items():
        url = f"https://api.worldbank.org/v2/country/{ISO3}/indicator/{code}"
        print(f"World Bank: {code}")
        resp = requests.get(url, params={"format": "json", "per_page": 200}, timeout=60)
        resp.raise_for_status()
        payload = resp.json()
        rows = payload[1] if len(payload) > 1 and payload[1] else []
        frames.append(pd.DataFrame(
            {"year": int(r["date"]), "indicator": name, "code": code, "value": r["value"]} for r in rows
        ))
    df = pd.concat(frames, ignore_index=True).sort_values(["indicator", "year"])
    df.to_csv(out_dir / "worldbank_indicators_long.csv", index=False)
    df.pivot(index="year", columns="indicator", values="value").to_csv(out_dir / "worldbank_indicators_wide.csv")
    print(f"  saved {len(df):,} rows -> {out_dir}")


DCS_BASE = "https://www.statistics.gov.lk/Agriculture/StaticalInformation/PaddyStatistics/"
# DCS serves these district x irrigation-type x season series (1979 to 2025) as Excel files
DCS_SERIES = {
    "Sown_Extent-Maha_Seasons-1979-2025": "sown_extent_maha.xlsx",
    "Sown_Extent-Yala_Seasons-1979-2025": "sown_extent_yala.xlsx",
    "Harvested_Extent-Maha_Seasons-1979-2025": "harvested_extent_maha.xlsx",
    "Harvested_Extent-Yala_Seasons-1979-2025": "harvested_extent_yala.xlsx",
    "Average_Yeild-Maha_Season-1979-2025": "average_yield_maha.xlsx",
    "Average_Yeild-Yala_Season-1979-2025": "average_yield_yala.xlsx",
    "Production-Maha_Season-1979-2025": "production_maha.xlsx",
    "Production-Yala_Season-1979-2025": "production_yala.xlsx",
}


def download_dcs() -> None:
    out_dir = RAW / "dcs"
    out_dir.mkdir(parents=True, exist_ok=True)
    for page, out_name in DCS_SERIES.items():
        print(f"DCS: {page}")
        resp = requests.get(DCS_BASE + page, timeout=120)
        resp.raise_for_status()
        if not resp.content.startswith(b"PK"):
            raise ValueError(f"{page} did not return an Excel file")
        (out_dir / out_name).write_bytes(resp.content)
        print(f"  saved -> {out_dir / out_name}")



# value column -> (file pattern, multiplier to reach the target unit)
FILES = {
    "sown_ha": ("sown_extent_{s}.xlsx", 1),
    "harvested_ha": ("harvested_extent_{s}.xlsx", 1),
    "yield_kg_ha": ("average_yield_{s}.xlsx", 1),
    "production_t": ("production_{s}.xlsx", 1000),  # raw unit: '000 metric tonnes
}
IRRIGATION = {"Major", "Minor", "Rainfed", "Total"}
DISTRICT_FIX = {
    "Killinochchi": "Kilinochchi",
    "Kilinochchiya": "Kilinochchi",
    "Mullativu": "Mullaitivu",
    "Mahaweli'H'": "Mahaweli H",
    "Mahaweli 'H'": "Mahaweli H",
    "Mahaweli  'H'": "Mahaweli H",
    "Sri Lanka": "Sri Lanka",
}


def clean_district(name: str) -> str:
    name = re.sub(r"\s+", " ", str(name)).strip().title()
    name = DISTRICT_FIX.get(name, name)
    return re.sub(r"Mahaweli\s*'?H'?", "Mahaweli H", name, flags=re.I)


def harvest_year(label) -> int | None:
    text = str(label).strip()
    if text in ("", "nan"):
        return None
    last = text.split("/")[-1]
    try:
        return int(float(last))
    except ValueError:
        return None


def parse_file(path: Path, season: str, value_name: str, factor: float) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None, dtype=object)
    is_district = raw.apply(lambda col: col.astype(str).str.strip().str.lower().eq("district"))
    hdr, dist_col = next((r, c) for c in raw.columns for r in raw.index if is_district.at[r, c])

    labels = raw.loc[hdr].ffill()
    below = raw.loc[hdr + 1].astype(str).str.strip().str.title()
    split = below.isin(IRRIGATION).any()

    # repair year labels: they must rise by one per season (fixes typos such as '198' for 1980)
    year_cols = [c for c in raw.columns if c != dist_col and pd.notna(labels[c]) and c > dist_col]
    years, prev_label, prev_year = {}, None, None
    for c in year_cols:
        label = labels[c]
        if label != prev_label:
            y = harvest_year(label)
            if prev_year is not None and (y is None or y != prev_year + 1):
                y = prev_year + 1
            prev_label, prev_year = label, y
        years[c] = (str(label).strip(), prev_year)

    records = []
    for r in raw.index[raw.index > hdr]:
        name = raw.at[r, dist_col]
        if pd.isna(name) or str(name).strip() == "":
            continue
        district = clean_district(name)
        for c in year_cols:
            kind = below[c] if split else "Total"
            if kind not in IRRIGATION:
                continue
            value = pd.to_numeric(str(raw.at[r, c]).replace(",", "").strip(), errors="coerce")
            records.append({
                "season": season.title(),
                "season_label": years[c][0] if season == "maha" else str(years[c][1]),
                "year": years[c][1],
                "district": district,
                "irrigation": kind,
                value_name: value * factor if pd.notna(value) else value,
            })
    return pd.DataFrame.from_records(records)


def build() -> pd.DataFrame:
    keys = ["season", "season_label", "year", "district", "irrigation"]
    merged = None
    for value_name, (pattern, factor) in FILES.items():
        parts = [parse_file(RAW / "dcs" / pattern.format(s=s), s, value_name, factor) for s in ("maha", "yala")]
        df = pd.concat(parts, ignore_index=True).drop(columns="season_label")
        merged = df if merged is None else merged.merge(df, on=keys[:1] + keys[2:], how="outer")
    merged["is_national_total"] = merged["district"].eq("Sri Lanka")
    return merged.sort_values(["year", "season", "district", "irrigation"]).reset_index(drop=True)



@dataclass
class DataIngestionConfig:
    paddy_table_path: Path = ROOT / "data" / "processed" / "paddy_district_season.csv"


class DataIngestion:
    def __init__(self):
        self.config = DataIngestionConfig()

    def initiate_data_ingestion(self, download: bool = True) -> Path:
        logging.info("Data ingestion started")
        try:
            if download:
                download_dcs()
                download_worldbank()
                download_faostat()
            table = build()
            self.config.paddy_table_path.parent.mkdir(parents=True, exist_ok=True)
            table.to_csv(self.config.paddy_table_path, index=False)
            logging.info("Saved %d rows to %s", len(table), self.config.paddy_table_path)
            return self.config.paddy_table_path
        except Exception as e:
            raise CustomException(e, sys)


if __name__ == "__main__":
    path = DataIngestion().initiate_data_ingestion(download="--skip-download" not in sys.argv)
    print(f"paddy table -> {path}")
