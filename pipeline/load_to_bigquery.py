"""
Extract every source table from Neon (Postgres) and load it into BigQuery `raw`.

Strategy: FULL RELOAD. Each run drops and recreates the raw tables, which:
  * keeps raw an exact mirror of the source
  * works on the free BigQuery Sandbox (no DML; fresh tables reset the 60-day expiry)

    python pipeline/load_to_bigquery.py
"""
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "generate"))
import bayou_data as bd  # noqa: E402

load_dotenv(ROOT / ".env")
creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
if creds and not Path(creds).is_absolute():
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(ROOT / creds)

PROJECT = os.environ.get("BQ_PROJECT", "bayou-brew-dw")
DATASET = os.environ.get("BQ_DATASET", "raw")
LOCATION = "US"


def main():
    t0 = time.time()
    client = bigquery.Client(project=PROJECT)
    ds = bigquery.Dataset(f"{PROJECT}.{DATASET}")
    ds.location = LOCATION
    client.create_dataset(ds, exists_ok=True)

    conn = bd.connect()
    loaded_at = datetime.now(timezone.utc)
    total = 0
    for table in bd.TABLE_ORDER:
        df = pd.read_sql(f"SELECT * FROM {table}", conn)
        # keep nullable integer columns as integers (pandas would turn them into floats)
        for col in df.columns:
            if col.endswith("_id") or col.endswith("_month"):
                df[col] = df[col].astype("Int64")
        df["_loaded_at"] = loaded_at
        table_id = f"{PROJECT}.{DATASET}.{table}"
        client.delete_table(table_id, not_found_ok=True)
        job = client.load_table_from_dataframe(
            df, table_id,
            job_config=bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE"),
        )
        job.result()
        total += len(df)
        print(f"  {table:<12} {len(df):>9,} rows → {table_id}")
    conn.close()
    print(f"Loaded {total:,} rows in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
