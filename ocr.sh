#!/bin/zsh
# OCR de las bases escaneadas (sin capa de texto): datos/bases → datos/ocr (mismo árbol).
# Uno a la vez y con 2 procesos: el notebook tiene 8 GB.
cd "${0:A:h}"
find datos/bases -name "*.pdf" | while read -r f; do
  out="datos/ocr/${f#datos/bases/}"
  [[ -s "$out" ]] && continue
  mkdir -p "${out:h}"
  echo "OCR: $f"
  ocrmypdf -l spa --skip-text --jobs 2 --optimize 0 --output-type pdf -q "$f" "$out" || ocrmypdf -l spa --force-ocr --jobs 2 --optimize 0 --output-type pdf -q "$f" "$out"
done
echo LISTO
