"""Reduz as imagens do site ao tamanho em que aparecem na tela (com folga para telas de alta densidade).

- logo.webp (aparece com até 48 px)            -> 160 px
- logo-creme.webp (rodapé, 84 px)              -> 256 px
- carrossel/*.webp (foto de até ~115 px de alto) -> 300 px de altura
- fotos/<marca>/*.webp (card, 230 px de alto)    -> 560 px de altura

Só reduz (nunca aumenta) e mantém a transparência. Rodar de novo não piora nada:
o que já está no tamanho certo é pulado.

Uso: ~/.venvs/recorte/bin/python scripts/reduzir_imagens.py
"""

import glob
import os

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RAIZ, "public")

REGRAS = [
    ("logo.webp", "lado", 160),
    ("logo-creme.webp", "lado", 256),
    ("carrossel/*.webp", "altura", 300),
    ("fotos/*/*.webp", "altura", 560),
]


def main():
    antes = depois = 0
    for padrao, modo, limite in REGRAS:
        for f in sorted(glob.glob(os.path.join(PUB, padrao))):
            im = Image.open(f)
            im.load()
            medida = max(im.size) if modo == "lado" else im.height
            if medida <= limite:
                continue
            escala = limite / medida
            novo = im.resize((max(1, round(im.width * escala)), max(1, round(im.height * escala))), Image.LANCZOS)
            a = os.path.getsize(f)
            novo.save(f, "WEBP", quality=90, alpha_quality=100, method=6)
            antes += a
            depois += os.path.getsize(f)
    print(f"ok: {antes // 1024} KB -> {depois // 1024} KB")


if __name__ == "__main__":
    main()
