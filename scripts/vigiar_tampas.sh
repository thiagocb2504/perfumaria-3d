#!/usr/bin/env bash
# Vigia a fila de renders da tampa separada (blender/vitrine_tampa.py) e converte cada casa para o site
# assim que o último recorte sai. Uso: scripts/vigiar_tampas.sh crivelli byredo ...
cd "$(dirname "$0")/.." || exit 1
inicio=$(mktemp); touch -d "-10 minutes" "$inicio"   # casas que começaram há pouco também contam
for slug in "$@"; do
  d="blender/sequencias/$slug"
  while true; do
    if [ -f "$d/info.json" ] && [ "$d/info.json" -nt "$inicio" ]; then
      n=$(python3 -c "import json;print(len(json.load(open('$d/info.json')).get('tampas',[])))" 2>/dev/null)
      ultimo=$(printf "%s/t%02d.png" "$d" $((n - 1)))
      if [ "${n:-0}" -gt 0 ] && [ -f "$ultimo" ] && [ "$ultimo" -nt "$d/info.json" ]; then
        sleep 10
        echo "$(date +%H:%M) convertendo $slug"
        ~/.venvs/recorte/bin/python scripts/vitrine_tampa_webp.py "$slug"
        break
      fi
    fi
    sleep 20
  done
done
rm -f "$inicio"
echo "$(date +%H:%M) todas convertidas"
