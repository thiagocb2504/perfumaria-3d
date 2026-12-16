"""Converte a absorção de volume do Cycles para o glTF (KHR_materials_volume), dentro de um .glb já exportado.

Cycles: T = exp(-densidade * (1 - cor) * d)      glTF: T = cor_gltf ^ (d / distancia)
Para dar a mesma cor na espessura típica d (thicknessFactor): distancia = d e cor_gltf = exp(-densidade * (1 - cor) * d).
Uso (Ubuntu): python3 ajustar_volume_glb.py ../public/models/arquivo.glb
"""
import json, math, struct, sys

caminho = sys.argv[1]
dados = open(caminho, "rb").read()
n_json = struct.unpack("<I", dados[12:16])[0]
j = json.loads(dados[20:20 + n_json])
resto = dados[20 + n_json:]
for m in j["materials"]:
    vol = m.get("extensions", {}).get("KHR_materials_volume")
    if not vol or vol.get("_ajustado"):
        continue
    d = vol["thicknessFactor"]
    dens = 1.0 / vol["attenuationDistance"]          # o exportador grava distancia = 1/densidade
    cor = [math.exp(-dens * (1 - c) * d) for c in vol["attenuationColor"]]
    vol["attenuationColor"], vol["attenuationDistance"] = cor, d
    print(m["name"], "-> cor", [round(c, 4) for c in cor], "distância", d)
novo = json.dumps(j, separators=(",", ":")).encode()
novo += b" " * ((4 - len(novo) % 4) % 4)
total = 12 + 8 + len(novo) + len(resto)
saida = dados[:8] + struct.pack("<I", total) + struct.pack("<I", len(novo)) + b"JSON" + novo + resto
open(caminho, "wb").write(saida)
print("ok", caminho, total, "bytes")
