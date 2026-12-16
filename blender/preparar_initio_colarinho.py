"""Desenha a gravação do colarinho dourado da Initio em alta resolução (rodar no Ubuntu, com Pillow).

Layout medido na foto de frente (in_frente.webp, colarinho de y=143 a y=179, 36 px de altura), de cima para baixo:
  borda lisa | fileira de bolinhas (12%) | dois frisos | faixa de chevrons (33% a 64%) | dois frisos |
  fileira de bolinhas (83%) | borda lisa.
Contagem na foto de frente: ~19 bolinhas e ~13 chevrons visíveis -> 48 bolinhas e 32 chevrons em volta.
Forma dos chevrons e bolinhas: foto oficial 3/4 (in_1.png), onde o colarinho aparece ampliado.
Saídas (texturas/): in_colar_cor.png (cor) e in_colar_normal.png (relevo, padrão OpenGL/glTF).
A textura cobre a volta inteira (u = ângulo) e a altura visível do colarinho (v = 0 embaixo, 1 em cima).
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "texturas")
LARG, ALT = 2048, 256          # volta inteira x altura visível
S = ALT / 36                   # px da textura por px da foto de frente


def y(foto_y):
    return (foto_y - 143) * S   # linha da foto -> linha da textura (0 = topo)


alt = Image.new("L", (LARG, ALT), 115)          # nível base do metal (0..255 = altura)
d = ImageDraw.Draw(alt)
# bordas lisas em relevo, frisos (sulcos e cordões)
d.rectangle((0, 0, LARG, y(146)), fill=180)                     # borda de cima
d.rectangle((0, y(149.6), LARG, y(150.4)), fill=60)             # sulco
d.rectangle((0, y(150.6), LARG, y(151.8)), fill=175)            # cordão
d.rectangle((0, y(152.6), LARG, y(153.6)), fill=55)             # sulco
d.rectangle((0, y(154), LARG, y(167.3)), fill=85)               # fundo rebaixado da faixa de chevrons
d.rectangle((0, y(167.6), LARG, y(168.4)), fill=55)             # sulco
d.rectangle((0, y(168.6), LARG, y(169.8)), fill=175)            # cordão
d.rectangle((0, y(170.2), LARG, y(171)), fill=60)               # sulco
d.rectangle((0, y(176), LARG, ALT), fill=180)                   # borda de baixo

# chevrons em relevo ("<", ponta para a esquerda vista de frente)
N_CHEV = 32
periodo = LARG / N_CHEV
yc, meia = y(160.6), (y(166.5) - y(154.8)) / 2
esp = periodo * 0.30          # lâminas largas, como na foto ampliada
for i in range(N_CHEV + 1):
    x0 = i * periodo + periodo * 0.18
    x1 = x0 + periodo * 0.55
    for sinal in (-1, 1):
        d.polygon([(x0, yc), (x0 + esp, yc), (x1 + esp, yc + sinal * meia), (x1, yc + sinal * meia)], fill=230)

# fileiras de bolinhas (domos)
N_BOL = 48
r = 1.35 * S                    # bolinhas: ~0,42 do espaçamento (foto de frente)
for yb in (y(147.5), y(173.2)):
    for i in range(N_BOL + 1):
        xb = (i + 0.5) * LARG / N_BOL
        for k in range(6, 0, -1):                     # domo: anéis concêntricos cada vez mais altos
            rr = r * k / 6
            d.ellipse((xb - rr, yb - rr, xb + rr, yb + rr), fill=int(150 + 100 * (1 - k / 6)))

alt = alt.filter(ImageFilter.GaussianBlur(1.6))       # quinas levemente arredondadas, como metal estampado
alt.save(os.path.join(OUT, "in_colar_altura.png"))

# cor: ouro; partes rebaixadas mais escuras (acumulam sombra), partes altas mais claras
OURO = (238, 190, 105)
ap = alt.load()
cor = Image.new("RGB", (LARG, ALT))
cp = cor.load()
for yy in range(ALT):
    for xx in range(LARG):
        k = 0.45 + 0.65 * ap[xx, yy] / 255
        cp[xx, yy] = tuple(min(255, round(c * k)) for c in OURO)
cor.save(os.path.join(OUT, "in_colar_cor.png"))

# relevo -> mapa de normais (+X direita, +Y para cima), com emenda contínua em u
normal = Image.new("RGB", (LARG, ALT))
npx = normal.load()
FORCA = 6.0
for yy in range(ALT):
    for xx in range(LARG):
        dx = (ap[(xx + 1) % LARG, yy] - ap[(xx - 1) % LARG, yy]) / 255
        dy = (ap[xx, min(ALT - 1, yy + 1)] - ap[xx, max(0, yy - 1)]) / 255
        nx, ny, nz = -dx * FORCA, dy * FORCA, 1.0
        n = math.sqrt(nx * nx + ny * ny + nz * nz)
        npx[xx, yy] = tuple(round((v / n * 0.5 + 0.5) * 255) for v in (nx, ny, nz))
normal.save(os.path.join(OUT, "in_colar_normal.png"))
print("colarinho:", N_CHEV, "chevrons e", N_BOL, "bolinhas por fileira | textura", LARG, "x", ALT)
