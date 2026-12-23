"""Deixa os .glb mais leves para a web: troca as texturas PNG por WebP (extensão oficial EXT_texture_webp).

Geometria, materiais e demais extensões ficam como estão; só as imagens mudam.
Texturas maiores que LADO_MAX são reduzidas (o frasco ocupa no máximo ~500 px na tela).
Mapas normais usam qualidade mais alta, porque erros neles viram relevo falso.

Uso (Ubuntu): ~/.venvs/recorte/bin/python blender/otimizar_glb.py blender/modelos/*.glb
Rodar de novo num arquivo já otimizado não faz nada (só PNG é convertido).
"""

import io
import json
import os
import struct
import sys

from PIL import Image

LADO_MAX = 1600
QUALIDADE = 90
QUALIDADE_NORMAL = 95


def ler_glb(caminho):
    b = open(caminho, "rb").read()
    assert b[:4] == b"glTF", "não é .glb"
    n_json = struct.unpack("<I", b[12:16])[0]
    dados = json.loads(b[20 : 20 + n_json])
    ini = 20 + n_json
    n_bin = struct.unpack("<I", b[ini : ini + 4])[0]
    binario = b[ini + 8 : ini + 8 + n_bin]
    return dados, binario


def gravar_glb(caminho, dados, binario):
    js = json.dumps(dados, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    js += b" " * (-len(js) % 4)
    binario += b"\0" * (-len(binario) % 4)
    total = 12 + 8 + len(js) + 8 + len(binario)
    with open(caminho, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binario), b"BIN\0") + binario)


def eh_normal(dados, indice_imagem):
    """a imagem é usada como normalTexture em algum material?"""
    texturas = [i for i, t in enumerate(dados.get("textures", [])) if t.get("source") == indice_imagem]
    for m in dados.get("materials", []):
        if m.get("normalTexture", {}).get("index") in texturas:
            return True
    return False


def para_webp(png, normal):
    im = Image.open(io.BytesIO(png))
    im.load()
    tem_alfa = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    im = im.convert("RGBA" if tem_alfa else "RGB")
    if tem_alfa and im.getchannel("A").getextrema()[0] == 255:
        im = im.convert("RGB")
    if max(im.size) > LADO_MAX:
        im.thumbnail((LADO_MAX, LADO_MAX), Image.LANCZOS)
    saida = io.BytesIO()
    im.save(saida, "WEBP", quality=QUALIDADE_NORMAL if normal else QUALIDADE, alpha_quality=100, method=6)
    return saida.getvalue(), im.size


def otimizar(caminho):
    dados, binario = ler_glb(caminho)
    vistas = dados["bufferViews"]
    trocas = {}
    for i, img in enumerate(dados.get("images", [])):
        if img.get("mimeType") != "image/png" or "bufferView" not in img:
            continue
        v = vistas[img["bufferView"]]
        ini = v.get("byteOffset", 0)
        novo, lado = para_webp(binario[ini : ini + v["byteLength"]], eh_normal(dados, i))
        trocas[img["bufferView"]] = novo
        img["mimeType"] = "image/webp"
        print(f"  {img.get('name', i)}: {v['byteLength'] // 1024} KB png -> {len(novo) // 1024} KB webp {lado[0]}x{lado[1]}")
    if not trocas:
        print("  nada a fazer")
        return
    # monta o bloco binário de novo, com cada vista alinhada em 4 bytes
    novo_bin = bytearray()
    for k, v in enumerate(vistas):
        pedaco = trocas.get(k)
        if pedaco is None:
            ini = v.get("byteOffset", 0)
            pedaco = binario[ini : ini + v["byteLength"]]
        novo_bin += b"\0" * (-len(novo_bin) % 4)
        v["byteOffset"] = len(novo_bin)
        v["byteLength"] = len(pedaco)
        novo_bin += pedaco
    dados["buffers"][0]["byteLength"] = len(novo_bin)
    # as texturas passam a apontar para a imagem WebP pela extensão oficial
    webp = {i for i, img in enumerate(dados["images"]) if img.get("mimeType") == "image/webp"}
    for t in dados.get("textures", []):
        if t.get("source") in webp:
            t.setdefault("extensions", {})["EXT_texture_webp"] = {"source": t.pop("source")}
    for chave in ("extensionsUsed", "extensionsRequired"):
        lista = dados.setdefault(chave, [])
        if "EXT_texture_webp" not in lista:
            lista.append("EXT_texture_webp")
    antes = os.path.getsize(caminho)
    gravar_glb(caminho, dados, bytes(novo_bin))
    print(f"  total: {antes // 1024} KB -> {os.path.getsize(caminho) // 1024} KB")


if __name__ == "__main__":
    for arq in sys.argv[1:]:
        print(os.path.basename(arq))
        otimizar(arq)
