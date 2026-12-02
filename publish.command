#!/bin/zsh
# Bayou Brew - push to GitHub, store secrets for GitHub Actions, start the first cloud run
cd "$(dirname "$0")"
source "$HOME/anaconda3/etc/profile.d/conda.sh"
conda activate bayoubrew

# 1. GitHub CLI
if ! command -v gh >/dev/null; then
  echo "=== Installing GitHub CLI ==="
  conda install -c conda-forge gh -y -q
fi

# 2. Log in to GitHub: no questions. The code is copied to your clipboard and GitHub opens
#    in your browser: paste the code, click Authorize.
if ! gh auth status >/dev/null 2>&1; then
  echo "=== GitHub login: paste the code (already copied) in the browser page and click Authorize ==="
  yes "" | gh auth login --hostname github.com --git-protocol https --web --scopes workflow --clipboard 2>&1 \
    || yes "" | gh auth login --hostname github.com --git-protocol https --web --scopes workflow
fi
gh auth status >/dev/null 2>&1 || { echo "❌ GitHub login didn't finish. Run this script again."; exit 1; }
gh auth setup-git

# 3. Git identity from your GitHub account (uses GitHub's private no-reply email)
if [ -z "$(git config --global user.name)" ]; then
  git config --global user.name "$(gh api user -q '.name // .login')"
fi
if [ -z "$(git config --global user.email)" ]; then
  git config --global user.email "$(gh api user -q '"\(.id)+\(.login)@users.noreply.github.com"')"
fi
echo "Committing as: $(git config --global user.name) <$(git config --global user.email)>"

# 4. Commit
mkdir -p .github/workflows
cp ci/daily.yml .github/workflows/daily.yml
[ -d .git ] || git init -b main
git add .
echo "=== Files going to GitHub (.env and keys/ must NOT appear) ==="
git status --short
if git status --short | grep -qE "( |/)\.env$| keys/"; then
  echo "❌ Secrets would be uploaded. Stopping."; exit 1
fi
git commit -q -m "Bayou Brew end-to-end pipeline" 2>/dev/null || echo "(nothing new to commit)"
git branch -M main

# 5. Create the repo (first time) and push
if git remote get-url origin >/dev/null 2>&1; then
  git push -u origin main
else
  gh repo create bayou-brew-data --public --source=. --push
fi

# 6. Store secrets in GitHub (encrypted; never visible in the repo)
echo "=== Saving secrets to GitHub Actions ==="
gh secret set NEON_URL --body "$(grep '^NEON_URL=' .env | cut -d= -f2-)"
gh secret set GCP_SA_KEY < "$(grep '^GOOGLE_APPLICATION_CREDENTIALS=' .env | cut -d= -f2-)"

# 7. Kick off the first cloud run
echo "=== Starting the daily pipeline on GitHub ==="
sleep 3
gh workflow run daily.yml && echo "Started. Watch it under the Actions tab."

echo ""
echo "=== DONE. Your repo: ==="
gh repo view --json url -q .url
