"""Tira o fundo branco liso de fotos de produto (ex.: Fragrantica), sem modelo de IA.

Só apaga o branco que encosta na borda da foto (preenchimento a partir das bordas),
então o branco de dentro do frasco (rótulo, tampa) fica intacto. A borda ganha
transparência suave conforme o quanto o pixel se afasta do branco, e a cor da
borda é limpa da mistura com o fundo para não sobrar halo claro.

Uso:
  ~/.venvs/recorte/bin/python scripts/recortar_fundo_branco.py ENTRADA SAIDA.webp [--tolerancia 18]
"""

import argparse

import numpy as np
from PIL import Image
from scipy import ndimage


def recortar(im, tolerancia):
    c = np.asarray(im.convert("RGB")).astype(np.float32)
    # distância ao branco: 0 = branco puro
    dist = 255 - c.min(axis=2)
    perto = dist < tolerancia
    # só conta como fundo o branco ligado às bordas da foto
    rotulos, _ = ndimage.label(perto)
    bordas = np.concatenate([rotulos[0], rotulos[-1], rotulos[:, 0], rotulos[:, -1]])
    ids = np.unique(bordas[bordas > 0])
    fundo = np.isin(rotulos, ids)
    # transparência suave numa faixa de 2 px em volta do fundo
    faixa = ndimage.binary_dilation(fundo, iterations=2) & ~fundo
    alfa = np.ones(dist.shape, np.float32)
    alfa[fundo] = 0
    alfa[faixa] = np.clip(dist[faixa] / 60, 0, 1)
    # limpa a mistura com o branco nas bordas semitransparentes
    a3 = np.clip(alfa, 0.05, 1)[..., None]
    limpo = np.clip((c - (1 - a3) * 255) / a3, 0, 255)
    meio = ((alfa > 0) & (alfa < 1))[..., None]
    c = np.where(meio, limpo, c)
    final = Image.fromarray(np.dstack([c, alfa * 255]).round().astype(np.uint8), "RGBA")
    caixa = final.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if caixa:
        m = 12
        caixa = (max(caixa[0] - m, 0), max(caixa[1] - m, 0), min(caixa[2] + m, final.width), min(caixa[3] + m, final.height))
        final = final.crop(caixa)
    return final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("saida")
    ap.add_argument("--tolerancia", type=float, default=18)
    ap.add_argument("--altura-max", type=int, default=1100)
    a = ap.parse_args()
    im = Image.open(a.entrada)
    if im.height > a.altura_max:
        im.thumbnail((10_000, a.altura_max), Image.LANCZOS)
    final = recortar(im, a.tolerancia)
    final.save(a.saida, quality=92, alpha_quality=100, method=6)
    print("ok", a.saida, final.size)


if __name__ == "__main__":
    main()
