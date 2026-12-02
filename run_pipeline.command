#!/bin/zsh
# Bayou Brew - run the whole pipeline on this Mac:
#   (first time) seed 12 months of history → add new days → load to BigQuery → dbt build
cd "$(dirname "$0")"
source "$HOME/anaconda3/etc/profile.d/conda.sh"
conda activate bayoubrew || { echo "Run setup.command first."; exit 1; }
pip install -q -r requirements.txt

export DBT_KEYFILE="$PWD/$(grep '^GOOGLE_APPLICATION_CREDENTIALS=' .env | cut -d= -f2-)"

fail() { echo ""; echo "❌ FAILED at: $1 — screenshot this window and send it to Claude."; exit 1; }

echo ""; echo "=== 1/4 Seed Neon with 12 months of history (first run only, ~2-4 min) ==="
python generate/seed_history.py --if-empty || fail "seed"

echo ""; echo "=== 2/4 Simulate new sales since the last run ==="
python generate/daily.py || fail "daily sales"

echo ""; echo "=== 3/4 Load Neon → BigQuery raw ==="
python pipeline/load_to_bigquery.py || fail "load to BigQuery"

echo ""; echo "=== 4/4 Build + test dbt models in BigQuery ==="
(cd dbt && dbt build --profiles-dir .) || fail "dbt build"

echo ""
echo "✅ PIPELINE COMPLETE. In BigQuery you now have datasets: raw, staging, marts."
echo "   The dashboard table is marts.obt_sales"
