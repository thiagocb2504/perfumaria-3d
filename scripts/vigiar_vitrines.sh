#!/usr/bin/env bash
# Vigia a fila de renders da vitrine (Blender) e converte cada casa para o site assim que o último quadro sai.
# Uso: scripts/vigiar_vitrines.sh crivelli byredo amouage ...
cd "$(dirname "$0")/.." || exit 1
for slug in "$@"; do
  d="blender/sequencias/$slug"
  while true; do
    if [ -f "$d/info.json" ]; then
      n=$(python3 -c "import json;print(json.load(open('$d/info.json'))['quadros'])")
      ultimo=$(printf "%s/q%02d.png" "$d" $((n - 1)))
      if [ -f "$ultimo" ] && [ "$ultimo" -nt "$d/info.json" ]; then
        sleep 15   # o Blender termina de gravar o arquivo
        echo "$(date +%H:%M) convertendo $slug"
        ~/.venvs/recorte/bin/python scripts/vitrine_webp.py "$slug" 84
        break
      fi
    fi
    sleep 30
  done
done
echo "$(date +%H:%M) todas convertidas"
