"""Prepara as texturas do Sospiro Vibrato (EDP 100 ml) — rodar no Ubuntu, com Pillow.

Entrada: referencias/sos_1.png (foto de produto da marca, via loja Venba; o site oficial da Sospiro não foi encontrado),
1040 x 1040, fundo cinza claro (248), frasco de frente: x 309-749, y 66-1037, centro x=528,5.
Saídas (pasta texturas/):
  sos_tampa_cor.png   tampa dourada (coroa de dois chifres + gola gravada "SOSPIRO") projetada de frente, como cor do metal
  sos_placa_cor.png   medalhão oval dourado (gravações + "VIBRATO" em verde) projetado de frente
  sos_placa_mr.png    glTF metal/rugosidade: ouro polido = metal; letras verdes = esmalte (não metal)
"""
import os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
foto = Image.open(os.path.join(REF, "sos_1.png")).convert("RGB")
K = float(os.environ.get("SOS_K_METAL", 0.80))     # cor do metal = foto / (ambiente x exposição)


def metal_da_foto(img):
    p = img.load()
    for y in range(img.height):
        for x in range(img.width):
            p[x, y] = tuple(round(255 * min(1.0, ((c / 255) ** 2.2) / K) ** (1 / 2.2)) for c in p[x, y])
    return img


TAMPA = (380, 60, 680, 348)
tampa = foto.crop(TAMPA).resize((1024, round(1024 * (TAMPA[3] - TAMPA[1]) / (TAMPA[2] - TAMPA[0]))), Image.LANCZOS)
metal_da_foto(tampa)
# a parede de cima abre para fora e reflete outra parte do estúdio que a gola reta: ganho por altura para bater com a foto
G_CIMA, G_GOLA = float(os.environ.get("SOS_G_CIMA", 1.0)), float(os.environ.get("SOS_G_GOLA", 0.88))
tp_ = tampa.load()
for y in range(tampa.height):
    y_f = TAMPA[1] + y * (TAMPA[3] - TAMPA[1]) / tampa.height
    g = G_GOLA if y_f > 300 else (G_CIMA if y_f < 285 else G_CIMA + (G_GOLA - G_CIMA) * (y_f - 285) / 15)
    for x in range(tampa.width):
        tp_[x, y] = tuple(min(255, round(c * g)) for c in tp_[x, y])
tampa.save(os.path.join(OUT, "sos_tampa_cor.png"))

PLACA = (370, 490, 678, 722)
placa = foto.crop(PLACA).resize((1024, round(1024 * (PLACA[3] - PLACA[1]) / (PLACA[2] - PLACA[0]))), Image.LANCZOS)
mr = Image.new("RGB", placa.size)
pp, mp = placa.load(), mr.load()
for y in range(placa.height):
    for x in range(placa.width):
        r, g, b = pp[x, y]
        verde = g > r + 10                                   # letras "VIBRATO" (e o veludo fora do oval)
        mp[x, y] = (0, round(0.45 * 255), 0) if verde else (0, round(0.12 * 255), 255)
metal_da_foto(placa)
G_PLACA = float(os.environ.get("SOS_G_PLACA", 0.93))
pq_ = placa.load()
for y in range(placa.height):
    for x in range(placa.width):
        pq_[x, y] = tuple(round(c * G_PLACA) for c in pq_[x, y])
placa.save(os.path.join(OUT, "sos_placa_cor.png"))
mr.save(os.path.join(OUT, "sos_placa_mr.png"))
print("texturas Sospiro prontas", tampa.size, placa.size)
