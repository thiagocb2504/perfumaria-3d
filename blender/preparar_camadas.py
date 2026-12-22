"""Recorta a foto oficial em uma camada por peça (rodar entre cf_ids e cf_aplica, de camadas_foto.py).

    ~/.venvs/recorte/bin/python blender/preparar_camadas.py creed bdk ...

1. Encaixe: escala e posição da máscara do modelo que melhor caem sobre os contornos da foto.
2. Camada de cada peça: só a parte da foto em que a peça aparece; o resto é continuado com a cor mais próxima, para nunca
   aparecer fundo ou peça vizinha numa quina ou quando a tampa sai.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, optimize

A = os.path.dirname(os.path.abspath(__file__))
exec(open(A + "/camadas_config.py", encoding="utf-8").read())
RECUO = 2.2                                              # px (da foto) descartados junto à borda de cada peça


def abrir(f):
    im = Image.open(A + "/referencias/" + f["foto"]).convert("RGBA").crop(f["corte"])
    W, H = im.width * f["k"], im.height * f["k"]
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3:] / 255
    pre = np.concatenate([a[..., :3] * al + 255 * (1 - al), a[..., 3:]], -1)   # sobre branco, para o contorno
    im = Image.fromarray(np.clip(pre, 0, 255).astype("uint8"), "RGBA")
    r, g, b, x = [c.resize((W, H), Image.LANCZOS) for c in im.split()]
    return np.stack([np.asarray(c) for c in (r, g, b)], -1).astype(np.float32), np.asarray(x).astype(np.float32)


def encaixar(M, F, al, k):
    fonte = al[..., None] if al.min() < 200 else F
    borda = M ^ ndimage.binary_erosion(M)
    ys, xs = np.where(borda)
    g_ = lambda s: sum(np.hypot(ndimage.gaussian_filter(fonte[..., c], s, order=(0, 1)), ndimage.gaussian_filter(fonte[..., c], s, order=(1, 0))) for c in range(fonte.shape[2]))
    cx, cy = xs.mean(), ys.mean()
    q = np.array([1.0, 0.0, 0.0])
    H, W = M.shape
    for s, passo in ((8 * k, 14 * k), (3 * k, 4 * k), (1.2 * k, 1.5 * k)):
        G = np.minimum(g_(s), np.percentile(g_(s), 98.5))
        custo = lambda q: -ndimage.map_coordinates(G, [(ys - cy) * q[0] + cy + q[2], (xs - cx) * q[0] + cx + q[1]], order=1).mean()
        e = passo / max(H, W) * 2
        ini = [q + [a * e, b * passo, c * passo] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
        ini = sorted(ini, key=custo)[:3]
        q = min((optimize.minimize(custo, i, method="Nelder-Mead", options=dict(initial_simplex=[i, i + [e, 0, 0], i + [0, passo, 0], i + [0, 0, passo]], xatol=1e-4, fatol=1e-4)) for i in ini), key=lambda r: r.fun).x
    s = q[0]
    return s, cx + q[1] - s * cx, cy + q[2] - s * cy


def levar(ids, e):
    s, tx, ty = e; H, W = ids.shape
    yy, xx = np.mgrid[0:H, 0:W]
    return ndimage.map_coordinates(ids, [(yy - ty) / s, (xx - tx) / s], order=0, mode="constant")


def continuar(F, bom, k):
    i = ndimage.distance_transform_edt(~bom, return_distances=False, return_indices=True)
    out = F[i[0], i[1]]
    mole = np.stack([ndimage.gaussian_filter(out[..., c], 2.5 * k) for c in range(3)], -1)
    return np.where(bom[..., None], F, mole)


def tampar(F, furo, k):
    """Preenche o buraco com um degradê suave das cores em volta."""
    w = (~furo).astype(np.float32); acum = np.zeros_like(F); peso = np.zeros(furo.shape, np.float32)
    for s in (2 * k, 5 * k, 12 * k, 30 * k, 70 * k):
        ws = ndimage.gaussian_filter(w, s)
        v = np.stack([ndimage.gaussian_filter(F[..., c] * w, s) for c in range(3)], -1) / np.maximum(ws, 1e-4)[..., None]
        q = np.clip(ws * 3, 0, 1) * (1 - peso); acum += v * q[..., None]; peso += q
    base = acum / np.maximum(peso, 1e-4)[..., None]
    return np.where(furo[..., None], base, F)


for slug in sys.argv[1:]:
    f = FOTOS[slug]; k = f["k"]; D = A + "/texturas/foto/"
    info = json.load(open(D + slug + "_ids.json"))
    F, al = abrir(f)
    if "nitidez" in f:
        F = np.clip(F + f["nitidez"] * (F - np.stack([ndimage.gaussian_filter(F[..., c], 0.9 * k) for c in range(3)], -1)), 0, 255)
    le = lambda n: (lambda a: np.where(a[..., 3] > 127, a[..., 0], 0))(np.asarray(Image.open(D + n).convert("RGBA")))
    ids0, idsT = le(slug + "_ids.png"), le(slug + "_ids_semtampa.png")
    arr = lambda a: (np.round(a / 10.0) * 10).astype(int)
    ids0, idsT = arr(ids0), arr(idsT)
    e = f.get("encaixe") or encaixar(ids0 > 0, F, al, k)
    ids = levar(ids0, e)
    M = ids > 0
    fg = al > 250 if al.min() < 200 else np.ones_like(M)
    if f.get("fundo_branco"):
        lab, _ = ndimage.label(F.min(-1) > 150)
        fg = ~np.isin(lab, np.unique(np.concatenate([lab[:, 0], lab[:, -1], lab[0], lab[-1]]))[1:])
    num = info["ids"]
    some = [num[n] for n in f["some"]]
    rec = None
    if "recorte" in f:
        im = Image.new("L", (M.shape[1] * 4, M.shape[0] * 4), 0)
        ImageDraw.Draw(im).polygon([((x - f["corte"][0]) * k * 4, (y - f["corte"][1]) * k * 4) for x, y in f["recorte"]["pontos"]], fill=255)
        alfa = np.asarray(im.resize((M.shape[1], M.shape[0]), Image.LANCZOS)); rec = alfa > 127
        cor = continuar(F, ndimage.distance_transform_edt(rec) > 1.0 * k, k)
        Image.fromarray(np.dstack([np.clip(cor, 0, 255).astype("uint8"), ndimage.gaussian_filter(alfa, 0.6)])).save(D + f"{slug}_recorte.png")
        rec = ndimage.distance_transform_edt(~rec) < 5 * k
    for g, membros in f["grupos"].items():
        lst = [num[n] for n in membros] + (some if g == "corpo" else [])
        bom = ndimage.distance_transform_edt(np.isin(ids, lst) & fg) > f.get("recuo", {}).get(g, 3.2 if g == "corpo" else RECUO) * k
        for x0, y0, x1, y1 in f.get("fora", {}).get(g, []):
            bom[(y0 - f["corte"][1]) * k:(y1 - f["corte"][1]) * k, (x0 - f["corte"][0]) * k:(x1 - f["corte"][0]) * k] = False
        if g in f.get("sem_dourado", []):
            bom &= ~ndimage.binary_dilation(F.max(-1) >= 110, iterations=2 * k)
        if rec is not None:
            bom = (bom | (rec & fg)) if g == "corpo" else bom if g == "tampa" else bom & ~rec
        base = tampar(continuar(F, bom, k), rec, k) if rec is not None and g == "corpo" else continuar(F, bom, k)
        Image.fromarray(np.clip(base, 0, 255).astype("uint8")).save(D + f"{slug}_{g}.jpg", quality=95, subsampling=0)
    pecas = {n: next((g for g, m in f["grupos"].items() if n in m), "some" if n in f["some"] else "fica") for n in num}
    json.dump(dict(encaixe=[float(x) for x in e], pecas=pecas), open(D + slug + ".json", "w"), indent=1)
    # conferência: contorno das peças sobre a foto
    c = F.copy()
    b = np.zeros_like(M)
    b[:, 1:] |= ids[:, 1:] != ids[:, :-1]; b[1:] |= ids[1:] != ids[:-1]
    c[b] = (255, 0, 0)
    Image.fromarray(np.clip(c, 0, 255).astype("uint8")).save(A + f"/previas/cf_{slug}.png")
    iou = (M & (al > 127)).sum() / (M | (al > 127)).sum() if al.min() < 200 else float("nan")
    print(slug, "encaixe", [round(float(x), 4) for x in e], "sobreposição", round(float(iou), 4), pecas)
