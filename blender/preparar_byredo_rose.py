"""Prepara a textura do rótulo do Byredo Rose of No Man's Land (rodar no Ubuntu, com Pillow).

Entrada: blender/referencias/by_1_full_no.jpg (foto oficial de frente, 2801 x 2800, câmera ~3,4° acima).
Saída:   blender/texturas/by_rotulo.png -> rótulo "desenrolado" do cilindro.

Como desenrolar: um ponto do rótulo no ângulo phi e altura z aparece na foto em
    x = CX + R * sen(phi)
    y = Y_EIXO - z + R * sen(alfa) * cos(phi)      (a câmera um pouco acima "abaixa" a frente)
Então, para cada pixel da textura (u = arco, v = altura), buscamos a cor na foto.
"""
import math, os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")

CX, Y_EIXO = 1388.5, 2378        # centro e linha do fundo (no eixo do cilindro), na foto
R = 505                           # raio da superfície do rótulo (px)
ALFA = math.asin(30 / 504)        # elevação da câmera (elipse do topo tem ~30 px de meia-altura)
MEIA_LARGURA = 442                # borda do rótulo na foto (px, a partir do centro)
Z_TOPO, Z_BASE = 787, 125         # altura do rótulo (px acima do fundo)
ESC = 2

foto = Image.open(os.path.join(REF, "by_1_full_no.jpg")).convert("RGB")
fx = foto.load()
phi_max = math.asin(MEIA_LARGURA / R)
largura = round(2 * R * phi_max * ESC)
altura = round((Z_TOPO - Z_BASE) * ESC)
tex = Image.new("RGB", (largura, altura))
tp = tex.load()


def amostra(x, y):
    """Cor bilinear da foto."""
    x0, y0 = int(x), int(y)
    dx, dy = x - x0, y - y0
    c = [0, 0, 0]
    for (xx, yy, w) in [(x0, y0, (1 - dx) * (1 - dy)), (x0 + 1, y0, dx * (1 - dy)),
                        (x0, y0 + 1, (1 - dx) * dy), (x0 + 1, y0 + 1, dx * dy)]:
        p = fx[xx, yy]
        for i in range(3):
            c[i] += p[i] * w
    return tuple(round(v) for v in c)


for i in range(largura):
    phi = -phi_max + 2 * phi_max * (i + 0.5) / largura
    x = CX + R * math.sin(phi)
    queda = R * math.sin(ALFA) * math.cos(phi)
    for j in range(altura):
        z = Z_TOPO - (j + 0.5) / ESC
        tp[i, j] = amostra(x, Y_EIXO - z + queda)
tex.save(os.path.join(OUT, "by_rotulo.png"))
print("rótulo", tex.size, "| arco", round(math.degrees(2 * phi_max), 1), "graus")

# ---- nivela a luz da foto: o papel fica com a mesma cor em toda a largura (o 3D aplica a própria luz) ----
PAPEL = (140, 139, 135)  # papel calibrado: a luz da cena clareia até a cor da foto (236, 234, 228)
tp = tex.load()
for i in range(largura):
    col = sorted(sum(tp[i, j]) / 3 for j in range(altura))
    nivel = col[int(len(col) * 0.9)]          # 90% mais claros = papel (o texto é minoria)
    k = (sum(PAPEL) / 3) / max(1, nivel)
    for j in range(altura):
        tp[i, j] = tuple(min(255, round(v * k)) for v in tp[i, j])
tex.save(os.path.join(OUT, "by_rotulo.png"))
print("luz nivelada")
