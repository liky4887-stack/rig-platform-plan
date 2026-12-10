#!/usr/bin/env bash
# Build the review document as a styled static page (same markdown-it render as
# before, plus the stylesheet and per-block direction for Arabic text).
set -euo pipefail
mkdir -p dist
cp style.css dist/style.css
{
  printf '%s\n' '<!doctype html>' '<html lang="en">' '<head>' \
    '<meta charset="utf-8">' '<meta name="viewport" content="width=device-width, initial-scale=1">' \
    '<title>12-rig platform plan review</title>' \
    '<link rel="preconnect" href="https://fonts.googleapis.com">' \
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' \
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Readex+Pro:wght@400;500;600;700&display=swap">' \
    '<link rel="stylesheet" href="style.css">' '</head>' '<body><main>'
  npx --yes markdown-it@15.0.3 docs/12-rig-plan-review.md
  printf '%s\n' '</main></body></html>'
} > dist/index.html.tmp
sed -E 's/<(h[1-6]|p|li|blockquote|table|pre|ul|ol|td|th)([ >])/<\1 dir="auto"\2/g' dist/index.html.tmp > dist/index.html
rm dist/index.html.tmp
