"""Prepara as texturas da Initio a partir do packshot oficial (rodar no Ubuntu, com Pillow).

Entrada: referencias/in_1.png (2160 x 2160, vista 3/4, fundo transparente).
Saídas (texturas/):
  in_foto.png -> a própria foto (fundo preto), projetada sobre o modelo pela câmera casada
  in_mr.png   -> mapa metal/aspereza no padrão glTF (G = aspereza, B = metal):
                 onde a foto é dourada vira metal polido; o resto, preto fosco
"""
import os
from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
foto = Image.open(os.path.join(REF, "in_1.png")).convert("RGBA")
fundo = Image.new("RGBA", foto.size, (10, 10, 10, 255))
fundo.alpha_composite(foto)
cor = fundo.convert("RGB")
cor.save(os.path.join(OUT, "in_foto.png"))

h, s, v = cor.convert("HSV").split()
ouro = Image.merge("RGB", (h, s, v)).point(lambda x: x)  # só para manter o tamanho
hp, sp, vp = h.load(), s.load(), v.load()
mascara = Image.new("L", cor.size, 0)
mp = mascara.load()
W, H = cor.size
for y in range(H):
    for x in range(W):
        if 12 <= hp[x, y] <= 45 and sp[x, y] > 60 and vp[x, y] > 55:   # tom dourado (amarelo-alaranjado)
            mp[x, y] = 255
mascara = mascara.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
metal = mascara
aspereza = mascara.point(lambda m: round(0.85 * 255 - (0.85 - 0.25) * m))     # 0,85 no preto (fosco) -> 0,25 no ouro
Image.merge("RGB", (Image.new("L", cor.size, 255), aspereza, metal)).save(os.path.join(OUT, "in_mr.png"))

# ---- calibração da cor: a foto já traz a luz do estúdio; o 3D ilumina de novo ----
# preto fosco (difuso) é escurecido bastante; o ouro (metal: brilha pelo reflexo) quase nada.
G_PRETO = float(os.environ.get("G_PRETO", 0.035))
G_OURO = float(os.environ.get("G_OURO", 0.85))
def lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
def srgb(l):
    l = max(0.0, min(1.0, l))
    return round(255 * (l * 12.92 if l <= 0.0031308 else 1.055 * l ** (1 / 2.4) - 0.055))
LIN = [lin(v) for v in range(256)]
cp, mk = cor.load(), mascara.load()
cal = Image.new("RGB", cor.size)
kp = cal.load()
for y in range(H):
    for x in range(W):
        g = G_PRETO + (G_OURO - G_PRETO) * mk[x, y] / 255
        kp[x, y] = tuple(srgb(LIN[c] * g) for c in cp[x, y])
# ---- placa do topo da tampa: ouro polido (na foto 3/4 ela reflete o teto escuro e parece preta) ----
# polígono = onde o topo da tampa cai na foto (impresso por projetar_foto_initio.py), encolhido 5% (moldura preta)
from PIL import ImageDraw
PLACA = [(917.8, 695.8), (1459.1, 424.7), (1461.5, 407.7), (1255.0, 252.1), (1228.1, 250.2), (691.2, 509.4),
         (687.2, 526.9), (889.4, 693.7)]
cx_ = sum(x for x, _ in PLACA) / len(PLACA); cy_ = sum(y for _, y in PLACA) / len(PLACA)
PLACA = [(cx_ + (x - cx_) * 0.95, cy_ + (y - cy_) * 0.95) for x, y in PLACA]
area = Image.new("L", cor.size, 0)
ImageDraw.Draw(area).polygon(PLACA, fill=255)
ap = area.load()
mr = Image.open(os.path.join(OUT, "in_mr.png")); mrp = mr.load()
OURO_POLIDO, OURO_GRAVADO = (200, 158, 85), (150, 112, 58)   # ouro da faixa do topo na foto de frente
for y in range(H):
    for x in range(W):
        if ap[x, y]:
            texto = mk[x, y] / 255                       # o texto é o que aparece dourado na foto
            kp[x, y] = tuple(round(a * (1 - texto) + b * texto) for a, b in zip(OURO_POLIDO, OURO_GRAVADO))
            mrp[x, y] = (255, round(255 * (0.18 + 0.22 * texto)), 255)
mr.save(os.path.join(OUT, "in_mr.png"))
cal.save(os.path.join(OUT, "in_foto.png"))
print("cor calibrada: preto x", G_PRETO, "| ouro x", G_OURO)
print("texturas da Initio prontas", cor.size)
