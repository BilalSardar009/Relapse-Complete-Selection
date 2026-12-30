#!/bin/bash
# Adds the run files that lie next to this folder and pushes everything to GitHub.
# usage: bash push_from_roihu.sh REPOSITORY [folder with the runs, default ../tdsc-models]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ $# -ge 1 ] || { echo "usage: bash push_from_roihu.sh REPOSITORY [folder with the runs]"; exit 1; }
REPO="${1#https://github.com/}"; REPO="${REPO%.git}"; REPO="${REPO%/}"; case "$REPO" in */*) ;; *) REPO="BilalSardar009/$REPO";; esac
RUNS="${2:-../tdsc-models}"
if [ -d "$RUNS" ]; then
  mkdir -p roihu/logs
  # logs of the jobs, at most 2 MB each; no weights, caches or environments
  find "$RUNS" -maxdepth 2 -type f \( -name "*.out" -o -name "*.err" -o -name "*.log" \) -size -2M -exec cp -n {} roihu/logs/ \;
  for f in roihu/logs/*.log; do [ -e "$f" ] && mv "$f" "$f.txt"; done
  echo "job logs added: $(ls roihu/logs | wc -l)"
else echo "NOTE: $RUNS not found, so no job logs are added. The rest is complete."; fi
rm -rf roihu/logs/*token* 2>/dev/null || true
echo "looking for secrets and large files"
if grep -rIlE "ghp_[A-Za-z0-9]{30}|github_pat_[A-Za-z0-9_]{30}|hf_[A-Za-z0-9]{30}|AKIA[0-9A-Z]{16}" --exclude=push_from_roihu.sh --exclude-dir=.git .; then echo "STOP: the files above contain something that looks like a key."; exit 1; fi
BIG=$(find . -path ./.git -prune -o -type f -size +95M -print); [ -z "$BIG" ] || { echo "STOP: too large for GitHub: $BIG"; exit 1; }
[ -d .git ] || { git init -q; git symbolic-ref HEAD refs/heads/main; }
git config user.name  >/dev/null || git config user.name "Bilal Sardar"
git config user.email >/dev/null || git config user.email "bilal.sardar@lut.fi"
git add -A
git diff --cached --quiet || git commit -qm "Relapse-Complete Selection: code, data and project page"
git remote remove origin 2>/dev/null || true
git remote add origin "https://github.com/$REPO.git"
echo "files: $(git ls-files | wc -l), size: $(du -sh --exclude=.git . | cut -f1)"
if [ -n "${DRY:-}" ]; then echo "DRY RUN, nothing pushed to $REPO"; exit 0; fi
# a repository that was created with a README has a first commit; it is kept in the history
if git fetch -q origin main 2>/dev/null; then git merge -q --allow-unrelated-histories -X ours -m "Join with the first commit on GitHub" FETCH_HEAD || { echo "STOP: could not join with the files on GitHub"; exit 1; }; fi
git push -u origin main && echo "PUSHED to https://github.com/$REPO"
