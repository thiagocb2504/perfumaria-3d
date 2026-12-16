"""Tira o fundo das fotos dos perfumes (public/fotos/<marca>/<slug>.webp) mantendo a resolução.

Roda com o ambiente do rembg (fora do projeto):
  ~/.venvs/recorte/bin/python scripts/recortar_fotos.py [--saida PASTA] [--modelo NOME] [arquivos...]
Sem arquivos: todas as fotos que ainda têm fundo (as já transparentes ficam como estão).
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image
from rembg import new_session, remove

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tem_fundo(im):
    if im.mode != "RGBA":
        return True
    return (np.asarray(im)[..., 3] < 10).mean() < 0.02


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=None, help="pasta de teste (padrão: sobrescreve em public/fotos)")
    ap.add_argument("--modelo", default="isnet-general-use")
    ap.add_argument("arquivos", nargs="*")
    args = ap.parse_args()
    arquivos = args.arquivos or sorted(glob.glob(os.path.join(RAIZ, "public", "fotos", "*", "*.webp")))
    sessao = new_session(args.modelo)
    for f in arquivos:
        im = Image.open(f)
        if not tem_fundo(im):
            continue
        rgb = im.convert("RGB")
        # recorte com refino de borda (alpha matting) para manter contornos finos do vidro e do metal
        out = remove(rgb, session=sessao, alpha_matting=True, alpha_matting_foreground_threshold=240,
                     alpha_matting_background_threshold=12, alpha_matting_erode_size=8)
        # a cor original fica intacta por dentro; nas bordas semitransparentes tira a mistura com o fundo
        # (sem isso fica um halo claro/cinza em volta do frasco)
        c = np.asarray(rgb).astype(np.float32)
        alfa = np.asarray(out.getchannel("A")).astype(np.float32) / 255
        borda = np.concatenate([c[:4].reshape(-1, 3), c[-4:].reshape(-1, 3), c[:, :4].reshape(-1, 3), c[:, -4:].reshape(-1, 3)])
        fundo = np.median(borda, 0)
        a3 = np.clip(alfa, 0.05, 1)[..., None]
        limpo = np.clip((c - (1 - a3) * fundo) / a3, 0, 255)
        meio = ((alfa > 0.02) & (alfa < 0.98))[..., None]
        c = np.where(meio, limpo, c)
        final = Image.fromarray(np.dstack([c, alfa * 255]).round().astype(np.uint8), "RGBA")
        # corta as bordas vazias, com folga
        caixa = final.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if caixa:
            m = 12
            caixa = (max(caixa[0] - m, 0), max(caixa[1] - m, 0), min(caixa[2] + m, final.width), min(caixa[3] + m, final.height))
            final = final.crop(caixa)
        destino = os.path.join(args.saida, os.path.relpath(f, os.path.join(RAIZ, "public", "fotos"))) if args.saida else f
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        final.save(destino, quality=92, alpha_quality=100, method=6)
        print("ok", os.path.relpath(destino, RAIZ) if not args.saida else destino, final.size)


if __name__ == "__main__":
    main()
