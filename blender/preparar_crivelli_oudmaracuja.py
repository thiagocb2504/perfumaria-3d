"""Prepara a textura do rótulo do Maison Crivelli Oud Maracujá (rodar no Ubuntu, com Pillow).

Entrada: referencias/mc_2.png (OM_FACE, packshot oficial de frente, 1046 x 1197, fundo branco).
Saída: texturas/mc_rotulo.png -> rótulo desenrolado em volta inteira do cilindro:
  frente (-72° a +72°) desenrolada da foto + resto em papel liso (textura de losangos tirada da própria foto).
Medidas na foto (bordas tiradas pelo lado esquerdo; a sombra azul à direita NÃO é vidro):
  centro x=522,9, raio do rótulo 126,6 px; câmera na altura do meio do rótulo (y=619), a ~9700 px
  (bordas do rótulo: 495,8/742,3 no centro e ~497,5/741 nos lados -> perspectiva, sem inclinação).
  Rótulo no plano do eixo: y=497,4 a 740,7.
Verso do rótulo: não há foto oficial -> papel liso (a revisar).
"""
import math, os
from PIL import Image, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
CX, R = 522.9, 126.6
D_CAM, Y_CAM = 9700.0, 619.0          # distância e altura da câmera da foto (px)
Y_TOPO, Y_BASE = 497.4, 740.7         # rótulo no plano do eixo
Y_MIN, Y_MAX = 501.0, 737.5           # amostra só por dentro (as bordas misturam com o vidro)
ESC = 3
foto = Image.open(os.path.join(REF, "mc_2.png")).convert("RGB")
fx = foto.load()
PHI_E, PHI_D = math.radians(-72), math.radians(72)
ALT = round((Y_BASE - Y_TOPO) * ESC)
volta = 2 * math.pi * R
L_FRENTE = round(R * (PHI_D - PHI_E) * ESC)
L_TOTAL = round(volta * ESC)


def amostra(x, y):
    x0, y0 = int(x), int(y)
    dx, dy = x - x0, y - y0
    c = [0.0, 0.0, 0.0]
    for xx, yy, w in ((x0, y0, (1 - dx) * (1 - dy)), (x0 + 1, y0, dx * (1 - dy)),
                      (x0, y0 + 1, (1 - dx) * dy), (x0 + 1, y0 + 1, dx * dy)):
        p = fx[xx, yy]
        for i in range(3):
            c[i] += p[i] * w
    return tuple(round(v) for v in c)


# frente desenrolada (a câmera um pouco acima "abaixa" a frente em R*sen(alfa)*cos(phi))
frente = Image.new("RGB", (L_FRENTE, ALT))
fp = frente.load()
for i in range(L_FRENTE):
    phi = PHI_E + (PHI_D - PHI_E) * (i + 0.5) / L_FRENTE
    m = D_CAM / (D_CAM - R * math.cos(phi))     # perspectiva: o que está mais perto da câmera aparece maior
    x = CX + R * math.sin(phi) * m
    for j in range(ALT):
        yy = Y_TOPO + (Y_BASE - Y_TOPO) * (j + 0.5) / ALT
        yy = min(Y_MAX, max(Y_MIN, yy))
        fp[i, j] = amostra(x, Y_CAM + (yy - Y_CAM) * m)

# nivela a luz da foto: o papel fica da mesma cor em toda a largura (o 3D aplica a própria luz)
PAPEL = tuple(int(v) for v in os.environ.get("MC_PAPEL", "236,236,244").split(","))
for i in range(L_FRENTE):
    ks = []
    for c in range(3):                     # por canal: tira também o tom azulado da sombra do papel
        col = sorted(fp[i, j][c] for j in range(ALT))
        ks.append(PAPEL[c] / max(1, col[int(len(col) * 0.8)]))
    for j in range(ALT):
        fp[i, j] = tuple(min(255, round(v * k)) for v, k in zip(fp[i, j], ks))

# papel liso para o resto da volta: retalho sem texto da própria foto, espelhado para emendar sem costura
i0 = round((math.radians(-70) - PHI_E) / (PHI_D - PHI_E) * L_FRENTE)
i1 = round((math.radians(-55) - PHI_E) / (PHI_D - PHI_E) * L_FRENTE)
retalho = frente.crop((i0, round(ALT * 0.60), i1, round(ALT * 0.95)))   # papel em branco à esquerda do texto
tile = Image.new("RGB", (retalho.width * 2, retalho.height * 2))
tile.paste(retalho, (0, 0)); tile.paste(ImageOps.mirror(retalho), (retalho.width, 0))
tile.paste(ImageOps.flip(retalho), (0, retalho.height)); tile.paste(ImageOps.flip(ImageOps.mirror(retalho)), (retalho.width, retalho.height))
rotulo = Image.new("RGB", (L_TOTAL, ALT))
for x in range(0, L_TOTAL, tile.width):
    for y in range(0, ALT, tile.height):
        rotulo.paste(tile, (x, y))
# a frente fica centrada em u = 0,5
x0 = round(L_TOTAL * (0.5 + PHI_E / (2 * math.pi)))   # u = 0,5 é o centro da frente
rotulo.paste(frente, (x0, 0))
rotulo.save(os.path.join(OUT, "mc_rotulo.png"))
print("rótulo", rotulo.size, "| frente", L_FRENTE, "px de", L_TOTAL)
