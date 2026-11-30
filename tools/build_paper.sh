#!/usr/bin/env bash
# Build the paper, check every number, and refresh the copies the app serves.
#   bash tools/build_paper.sh
set -euo pipefail
cd "$(dirname "$0")/../paper"
pdflatex -interaction=nonstopmode -halt-on-error lroi_paper >/dev/null
bibtex lroi_paper >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error lroi_paper >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error lroi_paper >/dev/null
cd ..
python check_claims.py paper/lroi_paper.tex
python check_claims.py paper/lroi_paper.pdf
cp paper/lroi_paper.pdf app/static/lroi_paper.pdf
rm -f app/static/paper_p*.png
pdftoppm -r 110 -png paper/lroi_paper.pdf app/static/paper_p
echo "paper built: $(pdfinfo paper/lroi_paper.pdf | awk '/Pages/{print $2}') pages; app copies refreshed"
