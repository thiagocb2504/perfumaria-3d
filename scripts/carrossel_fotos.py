"""Carrossel da página inicial: a foto oficial do campeão de cada casa, sem o fundo -> public/carrossel/<slug>.webp

O recorte é feito na foto grande (blender/referencias) e só depois reduzido para 300 px, para o contorno sair liso.
Uso: ~/.venvs/recorte/bin/python scripts/carrossel_fotos.py [--saida PASTA] [slug ...]
"""
import argparse
import os

import numpy as np
from PIL import Image
from scipy import ndimage

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g = {}
exec(open(f"{RAIZ}/blender/camadas_config.py", encoding="utf-8").read(), g)
FOTOS = {s: (f["foto"], f["corte"]) for s, f in g["FOTOS"].items()}
FUNDO_LISO = {"sospiro": 9, "initio": 14}                               # tolerância até a cor do fundo
FOTOS["amouage"] = ("jubilation40_full.jpg", None)


def recortar(slug, sessao):
    arq, corte = FOTOS[slug]
    im = Image.open(f"{RAIZ}/blender/referencias/{arq}")
    if corte:
        x0, y0, x1, y1 = corte
        im = im.crop((max(x0 - 20, 0), max(y0 - 20, 0), min(x1 + (0 if slug == "pdm" else 20), im.width), min(y1 + 20, im.height)))
    if im.mode == "RGBA" and np.asarray(im)[..., 3].min() < 10:         # já vem sem fundo: só tira a sombra
        c = np.asarray(im).astype(np.float32)
        rgb, a = c[..., :3], np.clip((c[..., 3] / 255 - 0.72) / 0.26, 0, 1)
    elif slug in FUNDO_LISO:                                             # fundo de uma cor só: apaga o que encosta na beirada
        rgb = np.asarray(im.convert("RGB")).astype(np.float32)
        k = 3 if im.width < 600 else 1
        if k > 1:                                                        # foto pequena: contorno calculado ampliado
            rgb = np.asarray(im.convert("RGB").resize((im.width * k, im.height * k), Image.LANCZOS)).astype(np.float32)
        d = np.abs(rgb - np.median(np.concatenate([rgb[:3].reshape(-1, 3), rgb[:, :3].reshape(-1, 3), rgb[:, -3:].reshape(-1, 3)]), 0)).max(-1)
        lab, _ = ndimage.label(d < FUNDO_LISO[slug])
        beira = np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]]))
        cheio = ndimage.binary_closing(np.pad(~np.isin(lab, beira[beira > 0]), 20), iterations=6)[20:-20, 20:-20]
        a = np.clip((ndimage.gaussian_filter(ndimage.binary_opening(cheio, iterations=2).astype(np.float32), 1.5) - 0.4) / 0.4, 0, 1)
    else:
        from rembg import remove
        rgb = np.asarray(im.convert("RGB")).astype(np.float32)
        a = np.asarray(remove(im.convert("RGB"), session=sessao(), only_mask=True)).astype(np.float32) / 255
        a = np.clip((ndimage.gaussian_filter(a, 1.2) - 0.45) / 0.35, 0, 1)
    lab, n = ndimage.label(a > 0.5)                                      # só o frasco, sem sobras soltas
    maior = np.argmax(ndimage.sum(a > 0.5, lab, range(1, n + 1))) + 1
    corpo = ndimage.binary_fill_holes(lab == maior)
    a = np.where(ndimage.binary_erosion(corpo, iterations=3), 1, a * ndimage.binary_dilation(corpo, iterations=2))
    # a cor da borda vem de 2 px para dentro, para não sobrar halo do fundo
    dentro = ndimage.binary_erosion(corpo, iterations=2)
    idx = ndimage.distance_transform_edt(~dentro, return_distances=False, return_indices=True)
    rgb = rgb[idx[0], idx[1]]
    out = Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")
    x0, y0, x1, y1 = out.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox()
    m = round((y1 - y0) * 0.01)
    tela = Image.new("RGBA", (x1 - x0 + 2 * m, y1 - y0 + 2 * m), (0, 0, 0, 0))
    tela.paste(out.crop((x0, y0, x1, y1)), (m, m))
    return tela.resize((round(tela.width * 300 / tela.height), 300), Image.LANCZOS)


ap = argparse.ArgumentParser()
ap.add_argument("--saida", default=f"{RAIZ}/public/carrossel")
ap.add_argument("slugs", nargs="*")
args = ap.parse_args()
_s = []


def sessao():
    if not _s:
        from rembg import new_session
        _s.append(new_session("isnet-general-use"))
    return _s[0]


os.makedirs(args.saida, exist_ok=True)
for s in args.slugs or sorted(FOTOS):
    im = recortar(s, sessao)
    im.save(f"{args.saida}/{s}.webp", "WEBP", quality=90, alpha_quality=100, method=6)
    print(s, im.size, os.path.getsize(f"{args.saida}/{s}.webp") // 1024, "KB")
