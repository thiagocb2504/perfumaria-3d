"""Leva a vitrine com tampa separada (blender/vitrine_tampa.py) para o site.

  blender/sequencias/<slug>/{inicio,sem,fim,tNN}.png + info.json
    -> public/vitrine/<slug>/{inicio,sem,fim,tNN}.webp + src/data/vitrines/<slug>.json

Uso: ~/.venvs/recorte/bin/python scripts/vitrine_tampa_webp.py mfk [qualidade]
As três imagens inteiras são recortadas na área que tem algo; os recortes da tampa e o caminho dela são
deslocados junto. WebP com transparência (a página creme aparece atrás).
"""
import json, os, sys, time
import numpy as np
from PIL import Image
from scipy import ndimage

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug = sys.argv[1]
qualidade = int(sys.argv[2]) if len(sys.argv) > 2 else 86
ORIG = os.path.join(RAIZ, "blender", "sequencias", slug)
DEST = os.path.join(RAIZ, "public", "vitrine", slug)
os.makedirs(DEST, exist_ok=True)
info = json.load(open(os.path.join(ORIG, "info.json"), encoding="utf-8"))
inteiras = ["inicio", "sem", "fim"]
nt = len(info["tampas"])
arquivos = inteiras + [f"t{k:02d}" for k in range(nt)]
falta = [a for a in arquivos if not os.path.exists(os.path.join(ORIG, a + ".png"))]
if falta:
    sys.exit(f"faltam {len(falta)} arquivos, ex.: {falta[0]}")

ims = {a: Image.open(os.path.join(ORIG, a + ".png")).convert("RGBA") for a in inteiras}
caixa = None
for im in ims.values():
    b = im.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
    caixa = b if caixa is None else (min(caixa[0], b[0]), min(caixa[1], b[1]), max(caixa[2], b[2]), max(caixa[3], b[3]))
M = 6
caixa = (max(0, caixa[0] - M), max(0, caixa[1] - M), min(info["largura"], caixa[2] + M), min(info["altura"], caixa[3] + M))
dx, dy = caixa[0], caixa[1]


def bordas_suaves(im, B=60, ALCANCE=55):
    """Sombra só colada na pedra (some com a distância) e nenhum corte reto na borda da imagem."""
    a = np.asarray(im.getchannel("A")).astype(float)
    solido = a > 240
    d = ndimage.distance_transform_edt(~solido)
    a = np.where(solido, a, a * np.clip(1 - d / ALCANCE, 0, 1) ** 2)
    h, w = a.shape
    fx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / B, 0, 1)
    fy = np.clip((h - 1 - np.arange(h)) / B, 0, 1)
    a *= np.minimum(fx[None, :], fy[:, None])
    im.putalpha(Image.fromarray(a.astype("uint8")))
    return im


for f in os.listdir(DEST):                 # tira os quadros da versão antiga (qNN.webp)
    os.remove(os.path.join(DEST, f))
total = 0
for a in inteiras:
    saida = os.path.join(DEST, a + ".webp")
    bordas_suaves(ims[a].crop(caixa)).save(saida, "WEBP", quality=qualidade, alpha_quality=92, method=6)
    total += os.path.getsize(saida)
tampas = []
for k, t in enumerate(info["tampas"]):
    im = Image.open(os.path.join(ORIG, f"t{k:02d}.png")).convert("RGBA")
    saida = os.path.join(DEST, f"t{k:02d}.webp")
    im.save(saida, "WEBP", quality=qualidade, alpha_quality=95, method=6)
    total += os.path.getsize(saida)
    tampas.append(dict(t, x=round(t["x"] - dx, 1), y=round(t["y"] - dy, 1), ox=t["ox"] - dx, oy=t["oy"] - dy, w=im.width, h=im.height))

novo = dict(info)
novo["largura"], novo["altura"] = caixa[2] - caixa[0], caixa[3] - caixa[1]
for k in ("frasco_base", "frasco_topo", "bico", "bico_ponta"):
    if k in novo:
        novo[k] = [round(novo[k][0] - dx, 1), round(novo[k][1] - dy, 1)]
novo["frasco_centro_x"] = round(info["frasco_centro_x"] - dx, 1)
c = info["caminho"]
novo["caminho"] = dict(u=c["u"], x=[round(v - dx, 1) for v in c["x"]], y=[round(v - dy, 1) for v in c["y"]], a=c["a"])
novo["tampas"] = tampas
a0 = ims["inicio"].getchannel("A")
linha = round(info["frasco_base"][1]) + 40
xs = [x for x in range(a0.width) if a0.getpixel((x, linha)) > 200]
novo["pedra"] = [round(xs[0] - dx, 1), round(xs[-1] - dx, 1), round(linha - dy, 1)]
novo["versao"] = int(time.time())
json.dump(novo, open(os.path.join(RAIZ, "src", "data", "vitrines", f"{slug}.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"{slug}: {novo['largura']}x{novo['altura']} + {nt} tampas | total {total / 1024:.0f} KB")
