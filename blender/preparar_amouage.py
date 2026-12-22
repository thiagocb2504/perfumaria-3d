"""Prepara o emblema do sol do Amouage: contorno real (Decision 42, mesmo emblema em branco sobre cinza, foto
oficial de 2048 px) e a cor/gravação da foto oficial do Jubilation 40. Sai em blender/texturas:
  j40_sol_contorno.json  pontos do contorno em px da foto do Jubilation 40, relativos ao centro do sol (y para cima)
  j40_sol_foto.png       recorte da foto (230 px de lado em volta do centro), ampliado
Uso: ~/.venvs/recorte/bin/python blender/preparar_amouage.py
"""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure

A = os.path.dirname(os.path.abspath(__file__))
dec = Image.open(A + "/referencias/am_decision42.png").convert("L").crop((900, 1000, 1150, 1250))
K = 6
g = np.asarray(dec.resize((250 * K, 250 * K), Image.LANCZOS)).astype(float)
g = ndimage.gaussian_filter(g, 2)
# fundo em degradê vertical: limiar no meio do caminho entre o fundo de cada linha e o branco do emblema
fundo = np.median(np.concatenate([g[:, :20], g[:, -20:]], 1), axis=1)
lim = (fundo + 222) / 2
m = g > lim[:, None]
rot, n = ndimage.label(m)
m = rot == rot[len(rot) // 2, len(rot) // 2]
m = ndimage.binary_fill_holes(m)
ys, xs = np.where(m)                                  # emblema simétrico: junta com o espelho (tira falhas de sombra)
c0 = (xs.min() + xs.max()) / 2
yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
m |= ndimage.map_coordinates(m.astype(float), [yy, 2 * c0 - xx], order=1) > 0.5
m |= (xx - c0) ** 2 + (yy - (ys.min() + ys.max()) / 2) ** 2 < (74 / 200 * (xs.max() - xs.min())) ** 2
d = ndimage.gaussian_filter(m.astype(float), 2.5)
c = max(measure.find_contours(d, 0.5), key=len)
ys, xs = np.where(m)
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
larg = xs.max() - xs.min()
esc = 200.0 / larg                                    # 200 px = largura do sol na foto do Jubilation 40
p = np.stack([(c[:, 1] - cx) * esc, -(c[:, 0] - cy) * esc], 1)[:-1]
p = measure.approximate_polygon(np.vstack([p, p[:1]]), 0.12)[:-1]
if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
    p = p[::-1]
json.dump([[round(float(a), 2), round(float(b), 2)] for a, b in p], open(A + "/texturas/j40_sol_contorno.json", "w"))
jub = Image.open(A + "/referencias/jubilation40_full.jpg").convert("RGB")
jub.crop((890, 908, 1120, 1138)).resize((920, 920), Image.LANCZOS).save(A + "/texturas/j40_sol_foto.png")
print("contorno:", len(p), "pontos | largura", round(np.ptp(p[:, 0]), 1), "altura", round(np.ptp(p[:, 1]), 1))


# ---------- camadas da foto oficial, uma por peça ----------
# Cada camada traz só a cor da própria peça: o que está na frente (texto, sol, medalha, cordão) é apagado e o que passa
# da borda é continuado com a cor mais próxima, para nunca aparecer fundo ou vizinho numa quina. As sombras macias que a
# medalha, o sol e o texto fazem no dourado ficam (são as da foto). Área: x 700-1310, y 340-1440 da foto, em 2x.
from PIL import ImageDraw

X0, Y0, X1, Y1 = 700, 340, 1310, 1440
E2 = 2
foto = jub.crop((X0, Y0, X1, Y1)).resize(((X1 - X0) * E2, (Y1 - Y0) * E2), Image.LANCZOS)
F = np.asarray(foto).astype(np.float32)
HH, WW = F.shape[:2]


def mascara(desenho):
    m = Image.new("L", (WW, HH), 0)
    desenho(ImageDraw.Draw(m), lambda x, y: ((x - X0) * E2, (y - Y0) * E2))
    return np.asarray(m) > 127


def poli(pts):
    return mascara(lambda d, t: d.polygon([t(*p) for p in pts], fill=255))


def linha(pts, larg):
    def f(d, t):
        q = [t(*p) for p in pts]
        d.line(q, fill=255, width=int(larg * E2), joint="curve")
        for x, y in q:
            d.ellipse((x - larg * E2 / 2, y - larg * E2 / 2, x + larg * E2 / 2, y + larg * E2 / 2), fill=255)
    return mascara(f)


def disco(x, y, r):
    return mascara(lambda d, t: d.ellipse((*t(x - r, y - r), *t(x + r, y + r)), fill=255))


def crescer(m, px):
    return ndimage.distance_transform_edt(~m) <= px * E2 if px > 0 else ndimage.distance_transform_edt(m) > -px * E2


def continuar(img, bom):
    """Fora da máscara: cor mais próxima, amaciada."""
    i = ndimage.distance_transform_edt(~bom, return_distances=False, return_indices=True)
    out = img[i[0], i[1]]
    mole = np.stack([ndimage.gaussian_filter(out[..., c], 4) for c in range(3)], -1)
    return np.where(bom[..., None], img, mole)


def tampar(img, furo):
    """Buraco (texto, sol, medalha): equação de Laplace em várias escalas + o grão do próprio dourado."""
    out, w = img.copy(), (~furo).astype(np.float32)
    acum, peso = np.zeros_like(img), np.zeros(furo.shape, np.float32)
    for s in (3, 6, 12, 24, 48, 96):
        ws = ndimage.gaussian_filter(w, s)
        v = np.stack([ndimage.gaussian_filter(img[..., c] * w, s) for c in range(3)], -1) / np.maximum(ws, 1e-4)[..., None]
        k = np.clip(ws * 3, 0, 1) * (1 - peso)
        acum += v * k[..., None]; peso += k
    base = acum / np.maximum(peso, 1e-4)[..., None]
    base = np.stack([ndimage.gaussian_filter(base[..., c], 8) for c in range(3)], -1)
    # grão: alta frequência de um trecho limpo do dourado, repetido em espelho
    a = img[int((905 - Y0) * E2):int((985 - Y0) * E2), int((790 - X0) * E2):int((890 - X0) * E2)]
    g = a - np.stack([ndimage.gaussian_filter(a[..., c], 6) for c in range(3)], -1)
    g = np.concatenate([np.concatenate([g, g[:, ::-1]], 1), np.concatenate([g[::-1], g[::-1, ::-1]], 1)], 0)
    g = np.tile(g, (HH // g.shape[0] + 1, WW // g.shape[1] + 1, 1))[:HH, :WW]
    d = np.clip(ndimage.distance_transform_edt(furo) / 5, 0, 1)[..., None]
    return img * (1 - d) + (base + g) * d


def salvar(nome, img):
    Image.fromarray(np.clip(img, 0, 255).astype("uint8")).save(A + "/texturas/" + nome)


exec(open(A + "/amouage_medidas.py", encoding="utf-8").read())      # contornos medidos (os mesmos do modelo)
M_OURO = poli(contorno_ouro_px())
M_VIDRO = poli(contorno_vidro_px())
M_TAMPA = poli(contorno_tampa_px())
M_GOLA = mascara(lambda d, t: d.rectangle((*t(912, 622), *t(1098, 648)), fill=255))
M_SOLP = poli([(1005 + x, 1023 - y) for x, y in json.load(open(A + "/texturas/j40_sol_contorno.json"))])
M_MED = disco(*MEDALHA)
M_CORD = linha(CORDAO_ESQ, 11.2) | linha(CORDAO_DIR, 11.2)


def barra(a, b, larg):                                # retângulo inclinado de pontas retas
    v = np.array(b, float) - np.array(a, float); v /= np.hypot(*v); n_ = np.array([-v[1], v[0]]) * larg / 2
    return poli([tuple(np.array(a) + n_), tuple(np.array(b) + n_), tuple(np.array(b) - n_), tuple(np.array(a) - n_)])


M_PONT = barra(*PONTEIRAS[0], 18.2) | barra(*PONTEIRAS[1], 18.2)
M_FIO = (linha(FIOS[0], 9.5) | linha(FIOS[1], 9.5)) & ~M_PONT & ~M_MED
t = np.asarray(Image.open(A + "/texturas/j40_texto.png").convert("RGBA").getchannel("A").resize((310 * E2, 115 * E2)))
M_TXT = np.zeros_like(M_MED)
yy0, xx0 = int((1192.5 - 57.5 - Y0) * E2), int((1005 - 155 - X0) * E2)
M_TXT[yy0:yy0 + t.shape[0], xx0:xx0 + t.shape[1]] = t > 40

frente_ = crescer(M_SOLP, 1.2) | crescer(M_MED, 1.2) | crescer(M_CORD, 1.2) | crescer(M_PONT, 1.2) | crescer(M_FIO, 1.2) | crescer(M_TXT, 1.5)
salvar("j40_f_cetim.png", tampar(continuar(F, crescer(M_OURO, -0.4) | (M_OURO & frente_)), frente_))
vid = crescer(M_VIDRO, -2.4) & ~crescer(M_OURO, 0.4) & ~crescer(M_CORD, 2)
salvar("j40_f_vidro.png", continuar(F, vid))
salvar("j40_f_tampa.png", continuar(F, crescer(M_TAMPA, -1.4)))
salvar("j40_f_gola.png", continuar(F, crescer(M_GOLA, -1) & ~crescer(M_CORD, 1)))
salvar("j40_f_cordao.png", continuar(F, crescer(M_CORD | M_FIO, -1.8)))
salvar("j40_f_medalha.png", continuar(F, crescer(M_MED, -1)))
salvar("j40_f_ponteiras.png", continuar(F, crescer(M_PONT, -1)))
salvar("j40_f_sol.png", continuar(F, crescer(M_SOLP, -1)))
# conferência: contornos por cima da foto
c = F.copy()
for m, cor in ((M_OURO, (255, 0, 0)), (M_VIDRO, (0, 0, 255)), (M_TAMPA, (0, 200, 0)), (M_CORD | M_FIO, (255, 0, 255)), (M_PONT, (0, 255, 255)), (M_MED, (255, 255, 0)), (M_GOLA, (0, 0, 0))):
    c[m ^ ndimage.binary_erosion(m, iterations=2)] = cor
Image.fromarray(c.astype("uint8")).save(A + "/previas/am_contornos.png")
print("camadas prontas")
