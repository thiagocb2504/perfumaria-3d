"""Aplica as notas do Fragrantica Brasil (scripts/fragrantica_notas.json) nos dados das marcas.

- Perfume com pirâmide no Fragrantica: topo, coração e fundo passam a vir de lá.
- Perfume sem pirâmide (nem no site oficial nem no Fragrantica): as notas ficam numa lista só
  ("sem_piramide": true) e o card mostra "Notas" em vez de inventar camadas.
- Tira de "a_revisar" os avisos de notas que ficaram resolvidos.

Uso: python3 scripts/aplicar_fragrantica.py && python3 scripts/montar_perfumes.py
"""
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.fragrantica.com.br/perfume/"
AVISO_NOTAS = re.compile(r"pirâmide|Fragrantica|Main Notes|matérias-primas|notas|Notas", re.I)

dados = json.load(open(os.path.join(RAIZ, "scripts", "fragrantica_notas.json"), encoding="utf-8"))
por_marca = {}
for chave, v in dados.items():
    if "|" in chave:
        marca, nome = chave.split("|", 1)
        por_marca.setdefault(marca, {})[nome] = v

for marca, itens in por_marca.items():
    arq = os.path.join(RAIZ, "src", "data", "marcas", marca + ".json")
    m = json.load(open(arq, encoding="utf-8"))
    nomes = {p["nome"]: p for p in m["perfumes"]}
    for nome, v in itens.items():
        p = nomes[nome]  # erro aqui = nome diferente entre os arquivos
        url = BASE + v["u"]
        if v.get("g"):
            p["piramide"] = {"topo": [], "coracao": v["g"], "fundo": []}
            p["sem_piramide"] = True
        else:
            p["piramide"] = {"topo": v["t"], "coracao": v["c"], "fundo": v["f"]}
            p.pop("sem_piramide", None)
        partes = [f"Fragrantica: {url}"]
        antigo = re.search(r"Site oficial[^:]*:\s*(https?://\S+?)(?=[\s)|]|$)", p.get("fonte_notas", ""))
        if antigo:
            partes.append(f"Site oficial: {antigo.group(1)}")
        if v.get("secreto"):
            partes.append("a Xerjoff não divulga as notas oficialmente")
        p["fonte_notas"] = " | ".join(partes)
        p["a_revisar"] = [a for a in p.get("a_revisar", []) if not AVISO_NOTAS.search(a)]
    json.dump(m, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{marca}: {len(itens)} perfumes atualizados")
