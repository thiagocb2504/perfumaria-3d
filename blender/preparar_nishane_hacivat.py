"""Prepara as texturas do Nishane Hacivat (Extrait de Parfum 50 ml) — rodar no Ubuntu, com Pillow.

Entrada: referencias/ni_1.jpg (packshot oficial de frente, nishane.com, 1459 x 1920, fundo branco).
Saídas (pasta texturas/):
  ni_frente.png  face da frente (x 443-1008, y 838-1403 da foto): creme liso + textos cinza tirados da foto
                 (a pintura é uniforme na foto: creme (228,221,205); o 3D aplica a própria luz)
  ni_disco.png   disco marrom do topo da tampa com "NISHANE" em cobre (mesma marca da frente, vista 3/4 da loja)
"""
import os
from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
env = lambda k, v: tuple(int(c) for c in os.environ.get(k, v).split(","))
CREME = env("NI_CREME", "228,221,205")       # cor da pintura (ganho calibrado na prévia)
TINTA = env("NI_TINTA", "82,88,95")          # cinza dos textos
FUNDO_FOTO, TINTA_FOTO = 0.299 * 228 + 0.587 * 221 + 0.114 * 205, 84.0

foto = Image.open(os.path.join(REF, "ni_1.jpg")).convert("L")
face = foto.crop((443, 838, 1008, 1403)).resize((1024, 1024), Image.LANCZOS)
fp = face.load()
tex = Image.new("RGB", face.size)
tp = tex.load()
mascara = Image.new("L", face.size)
mp = mascara.load()
for y in range(face.height):
    for x in range(face.width):
        a = (FUNDO_FOTO - fp[x, y]) / (FUNDO_FOTO - TINTA_FOTO)
        a = 0.0 if a < 0.12 else min(1.0, a)          # só o texto (ignora o leve sombreado da pintura)
        if y < 0.06 * face.height:
            a = 0.0                                   # faixa de cima: é a sombra da tampa, não pintura
        mp[x, y] = round(a * 255)
        tp[x, y] = tuple(round(c * (1 - a) + t * a) for c, t in zip(CREME, TINTA))
tex.save(os.path.join(OUT, "ni_frente.png"))

# disco do topo: marca "NISHANE" (recortada da frente) em cobre sobre marrom escuro
DISCO = env("NI_DISCO", "58,47,42")
COBRE = env("NI_COBRE", "196,128,84")
N = 1024
marca = foto.crop((528, 1068, 936, 1147))
larg = int(N * float(os.environ.get("NI_MARCA", "0.62")))
marca = marca.resize((larg, round(larg * marca.height / marca.width)), Image.LANCZOS)
mk = marca.load()
disco = Image.new("RGB", (N, N), DISCO)
dp = disco.load()
x0, y0 = (N - marca.width) // 2, (N - marca.height) // 2
for y in range(marca.height):
    for x in range(marca.width):
        a = (FUNDO_FOTO - mk[x, y]) / (FUNDO_FOTO - TINTA_FOTO)
        a = 0.0 if a < 0.12 else min(1.0, a)
        dp[x0 + x, y0 + y] = tuple(round(c * (1 - a) + t * a) for c, t in zip(DISCO, COBRE))
disco.save(os.path.join(OUT, "ni_disco.png"))
print("texturas Nishane prontas")
