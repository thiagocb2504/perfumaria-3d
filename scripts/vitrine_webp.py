"""Leva a sequência da vitrine do Blender para o site.

  blender/sequencias/<slug>/qNN.png + info.json  ->  public/vitrine/<slug>/qNN.webp + src/data/vitrines/<slug>.json

Uso: ~/.venvs/recorte/bin/python scripts/vitrine_webp.py mfk [qualidade]
A imagem é recortada à área que tem algo (frasco, pedra, sombra, caminho da tampa) e as medidas do
info.json são deslocadas junto. WebP com transparência: a página creme aparece atrás.
"""
import json, os, sys, time
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug = sys.argv[1]
qualidade = int(sys.argv[2]) if len(sys.argv) > 2 else 84
ORIG = os.path.join(RAIZ, "blender", "sequencias", slug)
DEST = os.path.join(RAIZ, "public", "vitrine", slug)
os.makedirs(DEST, exist_ok=True)

info = json.load(open(os.path.join(ORIG, "info.json"), encoding="utf-8"))
quadros = [os.path.join(ORIG, f"q{i:02d}.png") for i in range(info["quadros"])]
falta = [q for q in quadros if not os.path.exists(q)]
if falta:
    sys.exit(f"faltam {len(falta)} quadros, ex.: {falta[0]}")

# quadros de região: só a área da tampa foi renderizada; o resto vem do quadro 0 (emenda com degradê de 10 px)
from PIL import ImageDraw, ImageFilter
def montar(i):
    im = Image.open(quadros[i]).convert("RGBA")
    if i == 0 or "regiao" not in info:
        return im
    base = Image.open(quadros[0]).convert("RGBA")
    x0, y0, x1, y1 = info["regiao"]
    F = 10
    masc = Image.new("L", im.size, 0)
    ImageDraw.Draw(masc).rectangle((x0 + F, y0 + F, x1 - F, y1 - F), fill=255)
    masc = masc.filter(ImageFilter.GaussianBlur(F / 2))
    return Image.composite(im, base, masc)

# caixa comum a todos os quadros (alfa > 2)
caixa = None
for q in quadros:
    b = Image.open(q).getchannel("A") if q == quadros[0] else montar(quadros.index(q)).getchannel("A")
    b = b.point(lambda a: 255 if a > 2 else 0).getbbox()
    caixa = b if caixa is None else (min(caixa[0], b[0]), min(caixa[1], b[1]), max(caixa[2], b[2]), max(caixa[3], b[3]))
m = 6
caixa = (max(0, caixa[0] - m), max(0, caixa[1] - m), min(info["largura"], caixa[2] + m), min(info["altura"], caixa[3] + m))
dx, dy = caixa[0], caixa[1]

# a sombra no chão encosta na borda da imagem: some aos poucos nos últimos 60 px (sem corte reto no site)
def bordas_suaves(im, B=60, ALCANCE=55):
    import numpy as np
    from scipy import ndimage
    a = np.asarray(im.getchannel("A")).astype(float)
    # sombra de contato: o chão de sombra do Blender sai como um retângulo cinza; aqui ela fica só colada
    # na pedra e some com a distância (ALCANCE px)
    solido = a > 240
    d = ndimage.distance_transform_edt(~solido)
    queda = np.clip(1 - d / ALCANCE, 0, 1) ** 2
    a = np.where(solido, a, a * queda)
    h, w = a.shape
    x = np.arange(w)
    y = np.arange(h)
    fx = np.clip(np.minimum(x, w - 1 - x) / B, 0, 1)
    fy = np.clip((h - 1 - y) / B, 0, 1)
    a *= np.minimum(fx[None, :], fy[:, None])
    im.putalpha(Image.fromarray(a.astype("uint8")))
    return im

total = 0
for i, q in enumerate(quadros):
    im = bordas_suaves(montar(i).crop(caixa))
    saida = os.path.join(DEST, f"q{i:02d}.webp")
    im.save(saida, "WEBP", quality=qualidade, alpha_quality=90, method=6)
    total += os.path.getsize(saida)

def mover(p):
    return [round(p[0] - dx, 1), round(p[1] - dy, 1)]

novo = dict(info)
novo["largura"], novo["altura"] = caixa[2] - caixa[0], caixa[3] - caixa[1]
for k in ("frasco_base", "frasco_topo", "bico", "bico_ponta"):
    if k in novo:
        novo[k] = mover(novo[k])
novo["frasco_centro_x"] = round(info["frasco_centro_x"] - dx, 1)
# pedra medida na própria imagem (parte opaca do quadro 0, linha a linha abaixo da base do frasco)
q0 = Image.open(quadros[0]).getchannel("A")
linha = round(info["frasco_base"][1]) + 40
xs = [x for x in range(q0.width) if q0.getpixel((x, linha)) > 200]
novo["pedra"] = [round(xs[0] - dx, 1), round(xs[-1] - dx, 1), round(linha - dy, 1)]
novo["versao"] = int(time.time())
os.makedirs(os.path.join(RAIZ, "src", "data", "vitrines"), exist_ok=True)
json.dump(novo, open(os.path.join(RAIZ, "src", "data", "vitrines", f"{slug}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(quadros)} quadros {novo['largura']}x{novo['altura']} | total {total / 1024:.0f} KB | média {total / len(quadros) / 1024:.0f} KB")
