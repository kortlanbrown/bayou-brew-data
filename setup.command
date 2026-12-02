#!/bin/zsh
# Bayou Brew - one-time Mac setup (safe to re-run)
cd "$(dirname "$0")"
echo "=== Loading conda ==="
source "$HOME/anaconda3/etc/profile.d/conda.sh" || { echo "Could not find conda"; exit 1; }

if conda env list | grep -q "^bayoubrew "; then
  echo "=== Environment bayoubrew already exists ==="
else
  echo "=== Creating environment bayoubrew ==="
  conda create -n bayoubrew python=3.11 -y
fi
conda activate bayoubrew
python --version

echo "=== Installing packages (takes a few minutes) ==="
pip install -q -r requirements.txt
pip show faker dbt-bigquery | grep -E "^(Name|Version)"

echo "=== Setting up git ==="
[ -d .git ] || git init
git add .
git status --short

echo ""
echo "=== DONE. Check above: .env and keys/ must NOT be listed. ==="
