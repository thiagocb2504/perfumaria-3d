"""Prepara as texturas do BDK Gris Charnel a partir das fotos oficiais (rodar no Ubuntu, com Pillow).

Entradas (blender/referencias): gc_nome.png (frente) e gc_logo.png (fundo), packshots oficiais 1600 x 2100.
Saídas (blender/texturas):
  gc_rotulo.png  -> rótulo "desenrolado": frente + chanfro + lateral + chanfro + fundo
  gc_liquido.json -> cor do líquido por altura (linha da foto) e fator por posição horizontal

Medidas em pixels da foto: centro x=799, corpo meia-largura 226, chanfro 52 (de frente),
espessura estimada 280 px (0,62 da largura), rótulo de y 1004 a 1369.
"""
import json, os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
os.makedirs(OUT, exist_ok=True)

CX, HW, HD, C = 799, 226, 140, 52
CHANFRO_REAL = round(C * 2 ** 0.5)          # comprimento real da face do chanfro
LATERAL = 2 * HD - 2 * C                     # face lateral entre os chanfros
Y0, Y1 = 1004, 1369                          # altura do rótulo na foto da frente
ESC = 2                                      # textura em 2x para ficar nítida

frente = Image.open(os.path.join(REF, "gc_nome.png")).convert("RGB")
fundo = Image.open(os.path.join(REF, "gc_logo.png")).convert("RGB")
H = (Y1 - Y0) * ESC


def faixa(img, x0, x1, y0, y1, largura):
    return img.crop((x0, y0, x1, y1)).resize((round(largura * ESC), H), Image.LANCZOS)


pedacos = [
    faixa(frente, 716, CX + HW - C, Y0, Y1, CX + HW - C - 716),          # frente plana
    faixa(frente, CX + HW - C, 1019, Y0, Y1, CHANFRO_REAL),               # chanfro da frente (desfaz a perspectiva)
]
# lateral: papel branco (cor medida na frente) com as linhas pretas nas mesmas alturas da frente
px = frente.load()
papel = tuple(round(sum(px[x, y][i] for x in range(840, 860) for y in range(1080, 1100)) / 400) for i in range(3))
linhas = [y for y in range(Y0, Y1) if sum(px[990, y]) / 3 < 90]        # coluna x=990: só as linhas da moldura
coluna = Image.new("RGB", (1, Y1 - Y0), papel)
for y in linhas:
    coluna.putpixel((0, y - Y0), (20, 20, 20))
pedacos.append(coluna.resize((LATERAL * ESC, H), Image.NEAREST))
# fundo: a foto do fundo está ~4 px mais alta; ajusta a faixa vertical para as linhas casarem
pedacos.append(faixa(fundo, 590, 574 + C, 1000, 1371, CHANFRO_REAL))  # pula a borda escura do vidro
pedacos.append(faixa(fundo, 574 + C, 863, 1000, 1371, 863 - 574 - C))

largura = sum(p.width for p in pedacos)
rotulo = Image.new("RGB", (largura, H), (255, 255, 255))
x = 0
for p in pedacos:
    rotulo.paste(p, (x, 0))
    x += p.width
rotulo.save(os.path.join(OUT, "gc_rotulo.png"))

# ---- cor do líquido (sRGB 0-1) ----
def media(img, x, y, r=4):
    c = img.crop((x - r, y - r, x + r, y + r))
    px = list(c.get_flattened_data()) if hasattr(c, "get_flattened_data") else list(c.getdata())
    return [sum(p[i] for p in px) / len(px) / 255 for i in range(3)]


vertical = [(y, media(frente, 680, y)) for y in range(890, 1512, 20)]          # coluna fora do rótulo
ref_h = media(frente, 680, 1450)
horizontal = []
for x in range(CX - HW + 20, CX + HW - 19, 20):                                 # linha abaixo do rótulo
    c = media(frente, x, 1450)
    horizontal.append((x - CX, sum(c) / max(1e-6, sum(ref_h))))
json.dump({"vertical": vertical, "horizontal": horizontal, "x_coluna": 680 - CX},
          open(os.path.join(OUT, "gc_liquido.json"), "w"), indent=1)
print("rótulo", rotulo.size, "| amostras líquido", len(vertical), len(horizontal))

# ---- brilho do líquido: centro claro e quente, bordas malva (ajuste de uma fórmula à foto) ----
import itertools, math, statistics
px = frente.load()
pts = []
for y in range(900, 1466, 12):
    for x in range(650, 961, 12):
        if 716 <= x <= 1025 and 1000 <= y <= 1372:
            continue                                   # atrás do rótulo
        c = px[x, y]
        pts.append((x, y, sum(c) / 3, c))
lums = sorted(p[2] for p in pts)
L0, L1 = sum(lums[:20]) / 20, sum(lums[-20:]) / 20


def brilho(x, y, x0, y0, sx, su, sd, pw):
    dy = (y - y0) / (su if y < y0 else sd)
    dx = (x - x0) / sx
    return math.exp(-((dx * dx + dy * dy) ** pw))


melhor = None
for par in itertools.product([790, 800, 810], range(1120, 1260, 20), range(110, 220, 15),
                             range(250, 460, 30), range(180, 360, 20), [0.7, 0.85, 1.0, 1.2]):
    e = sum((L0 + (L1 - L0) * brilho(x, y, *par) - L) ** 2 for x, y, L, c in pts)
    if melhor is None or e < melhor[0]:
        melhor = (e, par)
erro, par = melhor
gs = [brilho(x, y, *par) for x, y, L, c in pts]
borda, centro = [], []
for ch in range(3):
    vs = [c[ch] for *_, c in pts]
    mg, mv = statistics.mean(gs), statistics.mean(vs)
    b = sum((g - mg) * (v - mv) for g, v in zip(gs, vs)) / sum((g - mg) ** 2 for g in gs)
    borda.append((mv - b * mg) / 255)
    centro.append((mv - b * mg + b) / 255)
d = json.load(open(os.path.join(OUT, "gc_liquido.json")))
d["brilho"] = {"x0": par[0], "y0": par[1], "sx": par[2], "sobe": par[3], "desce": par[4], "pot": par[5],
               "cor_borda": borda, "cor_centro": centro, "erro_medio": round((erro / len(pts)) ** 0.5, 1)}
json.dump(d, open(os.path.join(OUT, "gc_liquido.json"), "w"), indent=1)
print("brilho do líquido:", d["brilho"])
