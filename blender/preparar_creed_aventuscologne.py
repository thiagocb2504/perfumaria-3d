"""Prepara as texturas da Creed Aventus Cologne a partir da foto oficial (rodar no Ubuntu, com Pillow).

Entrada: blender/referencias/cr_1.jpg (packshot oficial, 2000 x 2000, fundo (230, 229, 225)).
Saídas (blender/texturas):
  cr_emblema.png -> "CREED" com as espadas cruzadas, com transparência (separado do vidro pelo contraste local)
  cr_placa.png   -> placa prateada com o cavaleiro e "AVENTUS COLOGNE"
  cr_faixa.png   -> textura da faixa cinza-cáqui (repete em volta do frasco)
"""
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
os.makedirs(OUT, exist_ok=True)
foto = Image.open(os.path.join(REF, "cr_1.jpg")).convert("RGB")
CX = 997

# ---- emblema CREED: letras e espadas têm bordas nítidas; o vidro atrás é só um degradê ----
EMB = (790, 1095, 1204, 1292)   # inclui as pontas das espadas
emb = foto.crop(EMB)
L = emb.convert("L")
# fundo estimado pela mediana (traços finos não "puxam" a mediana, então não sobra halo em volta das letras)
fundo = L.filter(ImageFilter.MedianFilter(31))
diferenca = ImageChops.difference(L, fundo)
mascara = diferenca.point(lambda v: 255 if v > 22 else 0).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))  # fecha o miolo das letras
# corta tudo abaixo do topo da faixa (laterais em y=1281, pico em "^" no centro em y=1240)
corte = Image.new("L", emb.size, 255)
d = ImageDraw.Draw(corte)
cx = CX - EMB[0]
MARGEM = 5   # os braços de baixo das espadas ficam logo acima do topo da faixa: corta 5 px abaixo dele
d.polygon([(0, 1281 + MARGEM - EMB[1]), (cx - 150, 1281 + MARGEM - EMB[1]), (cx, 1240 + MARGEM - EMB[1]),
           (cx + 150, 1281 + MARGEM - EMB[1]), (emb.width, 1281 + MARGEM - EMB[1]),
           (emb.width, emb.height), (0, emb.height)], fill=0)   # topo da faixa medido na foto
# (os braços de baixo das espadas passam POR CIMA da faixa: não cortar reto; a faixa sai pelo filtro de cor abaixo)
mascara = ImageChops.multiply(mascara, corte)
# o cromo não tem cor: tira da máscara o que for bege (textura da faixa aparecendo entre as espadas)
# (só na região abaixo do cruzamento das espadas, onde a faixa aparece; o resto do cromo fica intacto)
hsv_s = emb.convert("HSV").split()[1]
sem_cor = hsv_s.point(lambda v: 255 if v < 22 else 0).filter(ImageFilter.MinFilter(3))
regiao = Image.new("L", emb.size, 255)
ImageDraw.Draw(regiao).rectangle((0, 118, emb.width, emb.height), fill=0)   # parte de baixo (faixa + braços)
sem_cor = ImageChops.lighter(sem_cor, regiao)
mascara = ImageChops.multiply(mascara, sem_cor)
# tira pedacinhos soltos: só fica o que pertence às grandes formas (letras e espadas)
mp = mascara.load()
W_m, H_m = mascara.size
visto = [[False] * H_m for _ in range(W_m)]
for x0 in range(W_m):
    for y0 in range(H_m):
        if mp[x0, y0] > 128 and not visto[x0][y0]:
            pilha, comp = [(x0, y0)], []
            visto[x0][y0] = True
            while pilha:
                x, y = pilha.pop()
                comp.append((x, y))
                for nx_, ny_ in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx_ < W_m and 0 <= ny_ < H_m and not visto[nx_][ny_] and mp[nx_, ny_] > 128:
                        visto[nx_][ny_] = True
                        pilha.append((nx_, ny_))
            if len(comp) < 400:
                for x, y in comp:
                    mp[x, y] = 0
# braços de baixo das espadas: fita cromada em "^" medida na foto (do cruzamento às pontas), desenhada
# geometricamente — ali a separação por contraste se confunde com a borda clara da faixa logo abaixo
ESC_M = 4
bracos = Image.new("L", (mascara.width * ESC_M, mascara.height * ESC_M), 0)
db = ImageDraw.Draw(bracos)
def P(x, y):
    return ((x - EMB[0]) * ESC_M, (y - EMB[1]) * ESC_M)
db.polygon([P(812, 1269), P(826, 1261), P(996, 1221), P(1168, 1260), P(1186, 1267), P(1170, 1273),
            P(997, 1236), P(824, 1275)], fill=255)
bracos = bracos.resize(mascara.size, Image.LANCZOS)
mp2 = mascara.load()
for y in range(1224 - EMB[1], mascara.height):      # abaixo do cruzamento: só a fita desenhada
    for x in range(mascara.width):
        mp2[x, y] = 0
mascara = ImageChops.lighter(mascara, bracos)
mascara = mascara.filter(ImageFilter.GaussianBlur(0.8))
emb.putalpha(mascara)
emb.resize((emb.width * 2, emb.height * 2), Image.LANCZOS).save(os.path.join(OUT, "cr_emblema.png"))

# ---- placa (opaca) ----
PLACA = (778, 1338, 1210, 1620)   # região prateada sem cor (medida)
foto.crop(PLACA).resize(((PLACA[2] - PLACA[0]) * 2, (PLACA[3] - PLACA[1]) * 2), Image.LANCZOS) \
    .save(os.path.join(OUT, "cr_placa.png"))

# ---- faixa: tira da textura à esquerda da placa, com as pontas misturadas para repetir sem costura ----
TIRA = (680, 1292, 776, 1678)   # começa abaixo da borda clara do topo da faixa
tira0 = foto.crop(TIRA)
# o topo da faixa sobe até y=1235 no pico em "^": estende a textura para cima espelhando as próprias ondas
EXTRA = 1292 - 1235
tira = Image.new("RGB", (tira0.width, tira0.height + EXTRA))
tira.paste(tira0.crop((0, 0, tira0.width, EXTRA)).transpose(Image.FLIP_TOP_BOTTOM), (0, 0))
tira.paste(tira0, (0, EXTRA))
MISTURA = 20
w = tira.width - MISTURA
emenda = tira.crop((0, 0, w, tira.height))
fim = tira.crop((w, 0, tira.width, tira.height))
for i in range(MISTURA):
    a_ = i / MISTURA            # começo da tira vai virando o fim da tira: a última coluna encaixa na primeira
    c0 = emenda.crop((i, 0, i + 1, tira.height))
    c1 = fim.crop((i, 0, i + 1, tira.height))
    emenda.paste(Image.blend(c1, c0, a_), (i, 0))
emenda = emenda.resize((emenda.width * 2, emenda.height * 2), Image.LANCZOS)
emenda.save(os.path.join(OUT, "cr_faixa.png"))
print("emblema", emb.size, "| placa", PLACA, "| faixa", emenda.size)

# ---- calibração: a luz da prévia clareia superfícies foscas ~3x; escurece a cor base na mesma proporção ----
def ganho(arquivo, g):
    im = Image.open(os.path.join(OUT, arquivo))
    canais = im.split()
    def f(v):
        lin = (v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
        lin *= g
        s = lin * 12.92 if lin <= 0.0031308 else 1.055 * lin ** (1 / 2.4) - 0.055
        return max(0, min(255, round(s * 255)))
    tab = [f(v) for v in range(256)]
    rgb = [c.point(tab) for c in canais[:3]]
    Image.merge(im.mode, rgb + list(canais[3:])).save(os.path.join(OUT, arquivo))


G_FAIXA = float(os.environ.get("G_FAIXA", 0.285))
G_PLACA = float(os.environ.get("G_PLACA", 0.27))
G_EMBLEMA = float(os.environ.get("G_EMBLEMA", 0.6))
ganho("cr_faixa.png", G_FAIXA)
ganho("cr_placa.png", G_PLACA)
ganho("cr_emblema.png", G_EMBLEMA)
print("ganhos: faixa", G_FAIXA, "placa", G_PLACA, "emblema", G_EMBLEMA)

# ---- relevo do emblema: mapa de normais a partir do contorno (letras e espadas "saltam" do vidro) ----
# A transparência do emblema vira uma altura arredondada; as inclinações viram o mapa de normais
# (convenção OpenGL/glTF: +X direita, +Y para cima). Assim o cromo reflete a luz em qualquer ângulo.
emb_final = Image.open(os.path.join(OUT, "cr_emblema.png"))
alt = emb_final.split()[-1].filter(ImageFilter.GaussianBlur(4))
W_, H_ = alt.size
ap = alt.load()
normal = Image.new("RGB", (W_, H_))
npx = normal.load()
FORCA = 3.0
for y in range(H_):
    for x in range(W_):
        dx = (ap[min(W_ - 1, x + 1), y] - ap[max(0, x - 1), y]) / 255
        dy = (ap[x, min(H_ - 1, y + 1)] - ap[x, max(0, y - 1)]) / 255
        nx, ny, nz = -dx * FORCA, dy * FORCA, 1.0
        n = (nx * nx + ny * ny + nz * nz) ** 0.5
        npx[x, y] = tuple(round((v / n * 0.5 + 0.5) * 255) for v in (nx, ny, nz))
normal.save(os.path.join(OUT, "cr_emblema_normal.png"))
print("mapa de relevo do emblema", normal.size)
