"""Prepara as texturas do Xerjoff Erba Pura (EDP 100 ml) — rodar no Ubuntu, com Pillow.

Entrada: referencias/xj_1.png (galeria oficial xerjoff.com, 1604 x 1604, fundo transparente), frasco de frente
(x 489-1100, y 127-1482, centro x=795).
Saídas (pasta texturas/):
  xj_frente.png      face da frente do corpo: turquesa calibrado + "ERBA PURA" (creme) tirado da foto
  xj_placa_cor.png   placa dourada com o "X" gravado, projetada de frente (cor do metal)
  xj_tampa_cor.png   tampa dourada (ponta facetada + faixa "XERJOFF" + anel), projetada de frente (cor do metal)
"""
import os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
foto = Image.open(os.path.join(REF, "xj_1.png")).convert("RGBA")
fundo = Image.new("RGBA", foto.size, (255, 255, 255, 255)); fundo.alpha_composite(foto)
foto = fundo.convert("RGB")
K = float(os.environ.get("XJ_K_METAL", 1.15))
env = lambda k, v: tuple(int(c) for c in os.environ.get(k, v).split(","))


def metal_da_foto(img):
    p = img.load()
    for y in range(img.height):
        for x in range(img.width):
            p[x, y] = tuple(round(255 * min(1.0, ((c / 255) ** 2.2) / K) ** (1 / 2.2)) for c in p[x, y])
    return img


# face da frente: turquesa liso + texto creme ("ERBA PURA", x 756-840, y 1330-1380)
FR = (595, 590, 995, 1485)
TURQ = env("XJ_TURQ", "4,131,151")
CREME = env("XJ_CREME", "225,205,160")
reg = foto.crop(FR)
tex = Image.new("RGB", reg.size, TURQ)
rp, tp = reg.load(), tex.load()
for y in range(reg.height):
    for x in range(reg.width):
        xf, yf = x + FR[0], y + FR[1]
        if 740 <= xf <= 855 and 1320 <= yf <= 1390:
            r, g, b = rp[x, y]
            a = max(0.0, min(1.0, (r - 70) / (225 - 70)))          # o vermelho separa o creme do turquesa
            tp[x, y] = tuple(round(t * (1 - a) + c * a) for t, c in zip(TURQ, CREME))
# rebaixo em volta da placa (na foto um contorno turquesa mais escuro): copia a foto nessa faixa, na escala de cor calibrada
FOTO_TURQ = (46, 153, 174)
for y in range(reg.height):
    for x in range(reg.width):
        xf, yf = x + FR[0], y + FR[1]
        if 700 <= xf <= 902 and 866 <= yf <= 1162:
            r, g, b = rp[x, y]
            if not (r > 140 and b < r - 50):                  # fora do ouro
                tp[x, y] = tuple(min(255, round(c * t / ft)) for c, t, ft in zip((r, g, b), TURQ, FOTO_TURQ))
tex = tex.resize((1024, round(1024 * tex.height / tex.width)), Image.LANCZOS)
tex.save(os.path.join(OUT, "xj_frente.png"))

PLACA = (706, 872, 896, 1156)
metal_da_foto(foto.crop(PLACA).resize((640, round(640 * (PLACA[3] - PLACA[1]) / (PLACA[2] - PLACA[0]))), Image.LANCZOS)).save(
    os.path.join(OUT, "xj_placa_cor.png"))
TAMPA = (665, 120, 930, 592)
metal_da_foto(foto.crop(TAMPA).resize((640, round(640 * (TAMPA[3] - TAMPA[1]) / (TAMPA[2] - TAMPA[0]))), Image.LANCZOS)).save(
    os.path.join(OUT, "xj_tampa_cor.png"))
print("texturas Xerjoff prontas")
