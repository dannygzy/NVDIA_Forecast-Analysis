#!/usr/bin/env bash
# Render the Markdown reports to self-contained HTML (figures embedded). Run from reports/.
PANDOC="${PANDOC:-/c/Program Files/RStudio/resources/app/bin/quarto/bin/tools/pandoc.exe}"
for f in NVDA_MonteCarlo_Research_Report RESEARCH_LOG; do
  "$PANDOC" "$f.md" -f gfm+tex_math_dollars -t html5 -s --embed-resources --mathml --toc --toc-depth=2 \
    --css report.css --metadata title="$(head -1 $f.md | sed 's/^# //')" -o "$f.html" && echo "rendered $f.html"
done
