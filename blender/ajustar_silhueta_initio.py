"""Ajuste fino da Initio pela silhueta da foto 3/4 oficial (in_1.png), com as medidas de frente fixas.

Medidas fixas (foto de frente in_frente.webp), em unidades da largura W=1:
  faces laterais 1,24 | ombro 0,126 | tampa 0,92 x 0,32 | colarinho aparente 0,174, raio 0,22 | chanfro vertical 0,045
Livres: espessura D, profundidade da tampa TD, deslocamento da tampa (tx, ty) e a câmera (giro, elevação,
distância, foco, centro). O modelo é projetado, as silhuetas de corpo/colarinho/tampa são rasterizadas e
comparadas com o recorte (alfa) da foto: maximiza a sobreposição (IoU).
"""
import os
import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
ESC = 4                                        # trabalha em 540 x 540
alfa = Image.open(os.path.join(AQUI, "referencias", "in_1.png")).split()[-1].resize((2160 // ESC, 2160 // ESC))
FOTO = np.array(alfa) > 128
HS, CT, TW, TH, GAP, CR, CV = 1.24, 0.126, 0.92, 0.32, 0.174, 0.22, 0.045


def octo(hw, hd, c, z, dx=0.0, dy=0.0):
    return [(x + dx, y + dy, z) for x, y in [(-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c),
                                             (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c)]]


def partes(D, TD, tx, ty):
    corpo = octo(0.5, D / 2, CV, 0) + octo(0.5, D / 2, CV, HS) + octo(0.5 - CT, D / 2 - CT, max(0.01, CV - CT * 0.4), HS + CT)
    zt = HS + CT
    colar = [(tx + CR * np.cos(a), ty + CR * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)
             for z in (zt, zt + GAP)]
    z0 = zt + GAP
    tampa = octo(TW / 2, TD / 2, 0.045, z0, tx, ty) + octo(TW / 2, TD / 2, 0.045, z0 + TH, tx, ty)
    return [np.array(corpo), np.array(colar), np.array(tampa)]


def camera(yaw, pitch, dist):
    alvo = np.array([0.0, 0.0, HS / 2])
    d = np.array([-np.sin(yaw) * np.cos(pitch), -np.cos(yaw) * np.cos(pitch), np.sin(pitch)])
    cam = alvo + d * dist
    fwd = (alvo - cam) / np.linalg.norm(alvo - cam)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return cam, right, up, fwd


def casco(p):
    p = sorted(map(tuple, p))
    if len(p) < 3:
        return p
    def cruz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    inf, sup = [], []
    for q in p:
        while len(inf) >= 2 and cruz(inf[-2], inf[-1], q) <= 0:
            inf.pop()
        inf.append(q)
    for q in reversed(p):
        while len(sup) >= 2 and cruz(sup[-2], sup[-1], q) <= 0:
            sup.pop()
        sup.append(q)
    return inf[:-1] + sup[:-1]


def mascara(par):
    D, TD, tx, ty, yaw, pitch, dist, f, cx, cy = par
    cam, right, up, fwd = camera(yaw, pitch, dist)
    img = Image.new("L", FOTO.shape[::-1], 0)
    dr = ImageDraw.Draw(img)
    for pts in partes(D, TD, tx, ty):
        v = pts - cam
        x, y, z = v @ right, v @ up, v @ fwd
        px = (cx + f * x / z) / ESC
        py = (cy - f * y / z) / ESC
        dr.polygon(casco(np.stack([px, py], 1)), fill=255)
    return np.array(img) > 128


def custo(par):
    D, TD, tx, ty, yaw, pitch, dist, f, cx, cy = par
    if not (0.4 < D < 1.2 and 0.3 < TD < 1.0 and 2 < dist < 60 and f > 500):
        return 1.0
    m = mascara(par)
    inter = np.logical_and(m, FOTO).sum()
    uniao = np.logical_or(m, FOTO).sum()
    return 1 - inter / uniao


def nelder_mead(f, x0, passos, it=1500):
    n = len(x0)
    simp = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * passos[i] for i in range(n)]
    vals = [f(s) for s in simp]
    for _ in range(it):
        o = np.argsort(vals); simp = [simp[i] for i in o]; vals = [vals[i] for i in o]
        c = np.mean(simp[:-1], axis=0)
        r = c + (c - simp[-1]); fr = f(r)
        if fr < vals[0]:
            e = c + 2 * (c - simp[-1]); fe = f(e)
            simp[-1], vals[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < vals[-2]:
            simp[-1], vals[-1] = r, fr
        else:
            k = c + 0.5 * (simp[-1] - c); fk = f(k)
            if fk < vals[-1]:
                simp[-1], vals[-1] = k, fk
            else:
                simp = [simp[0] + 0.5 * (s - simp[0]) for s in simp]; vals = [f(s) for s in simp]
    i = int(np.argmin(vals)); return simp[i], vals[i]


x0 = [0.793, 0.55, 0.0, 0.0, np.radians(39.4), np.radians(38.4), 11.54, 9330, 1080, 1234]
passos = [0.05, 0.08, 0.04, 0.04, np.radians(3), np.radians(3), 2, 800, 30, 30]
x, e = nelder_mead(custo, x0, passos)
x, e = nelder_mead(custo, x, [p * 0.3 for p in passos])
D, TD, tx, ty, yaw, pitch, dist, f, cx, cy = x
print(f"sobreposição {100 * (1 - e):.2f}% | D/W {D:.3f} | tampa: profundidade {TD:.3f}, deslocamento ({tx:.3f}, {ty:.3f})")
print(f"câmera: giro {np.degrees(yaw):.2f}° elevação {np.degrees(pitch):.2f}° distância {dist:.2f} foco {f:.0f} "
      f"centro ({cx:.0f}, {cy:.0f})")
