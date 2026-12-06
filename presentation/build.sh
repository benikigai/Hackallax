#!/usr/bin/env bash
# Rebuild the slide deck (slides.html) from final_presentation.ipynb.
#   ./build.sh            export slides only (what you need after editing the notebook)
#   ./build.sh --all      also regenerate figures and the CAD viewer (see README.md)
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${1:-}" == "--all" ]]; then
  python3 build/make_figures.py
  if [[ -n "${OCP_PYTHON:-}" ]]; then   # python with cadquery-ocp installed
    "$OCP_PYTHON" build/export_cad.py ../cad/curtis_blockout.step build/viewer/cad_parts
  fi
  (cd build/viewer && npm install --silent && node build.mjs)
fi

jupyter nbconvert final_presentation.ipynb --to slides --output slides \
  --SlidesExporter.reveal_url_prefix=assets/vendor/reveal.js \
  --SlidesExporter.reveal_theme=black \
  --SlidesExporter.reveal_transition=fade \
  --SlidesExporter.reveal_width=1280 \
  --SlidesExporter.reveal_height=720 \
  --SlidesExporter.reveal_number=c/t \
  --SlidesExporter.jquery_url=assets/vendor/jquery.min.js \
  --SlidesExporter.require_js_url=assets/vendor/require.js \
  --SlidesExporter.mathjax_url=assets/vendor/mathjax-stub.js
# nbconvert names it slides.slides.html; keep one clean name
mv -f slides.slides.html slides.html
echo "Open slides.html in a browser (works offline). Press S for speaker notes."
