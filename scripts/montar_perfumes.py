"""Monta src/data/perfumes.json (formato do roteiro, item 4.1) a partir da pesquisa de cada marca.

Entrada: src/data/marcas/<slug>.json (um por marca, feito na pesquisa) + src/frascos.js (frasco 3D e cor da névoa).
Marca ainda sem pesquisa entra só com os nomes dos perfumes do roteiro e tudo marcado "a revisar".
Uso: python3 scripts/montar_perfumes.py
"""
import json, os, re, unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCAS = os.path.join(RAIZ, "src", "data", "marcas")
SAIDA = os.path.join(RAIZ, "src", "data", "perfumes.json")

# lista do roteiro (4.3); o primeiro de cada marca é o campeão
ROTEIRO = {
    "amouage": ("Amouage", ["Jubilation 40", "Guidance", "Guidance 46", "Reflection Man", "Reflection 45", "Interlude Man", "Jubilation XXV", "Honour Woman", "Outlands", "Purpose"]),
    "bdk": ("BDK Parfums", ["Gris Charnel", "Gris Charnel Extrait", "Rouge Smoking", "Pas ce Soir", "Pas ce Soir Extrait", "Tabac Rose", "Crème de Cuir", "Bouquet de Hongrie", "Villa Néroli", "Sel d'Argent"]),
    "byredo": ("Byredo", ["Rose of No Man's Land", "Bal d'Afrique", "Gypsy Water", "Mojave Ghost", "Blanche", "Bibliothèque", "Black Saffron", "Super Cedar", "La Tulipe", "Mixed Emotions"]),
    "creed": ("Creed", ["Aventus Cologne", "Aventus", "Aventus for Her", "Silver Mountain Water", "Green Irish Tweed", "Millésime Impérial", "Viking", "Original Santal", "Virgin Island Water", "Himalaya"]),
    "initio": ("Initio Parfums Privés", ["Oud for Greatness", "Side Effect", "Musk Therapy", "Rehab", "Paragon", "Atomic Rose", "Absolute Aphrodisiac", "Blessed Baraka", "Narcotic Delight", "High Frequency"]),
    "crivelli": ("Maison Crivelli", ["Oud Maracujá", "Hibiscus Mahajád", "Iris Malikhân", "Papyrus Moléculaire", "Santal Volcanique", "Citrus Batikanga", "Rose Saltifolia", "Tubéreuse Astrale", "Oud Cadenza", "Patchouli Magnetik"]),
    "mfk": ("Maison Francis Kurkdjian", ["Baccarat Rouge 540", "Baccarat Rouge 540 Extrait", "Gentle Fluidity Gold", "Gentle Fluidity Silver", "Grand Soir", "Oud Satin Mood", "Oud Silk Mood", "Amyris Homme", "Aqua Universalis", "Masculin Pluriel"]),
    "nishane": ("Nishane", ["Hacivat", "Ani", "Hundred Silent Ways", "Wulong Cha", "Fan Your Flames", "Ani X", "Nefs", "Tero", "Ege", "Sultan Vetiver"]),
    "pdm": ("Parfums de Marly", ["Delina", "Layton", "Althaïr", "Herod", "Percival", "Carlisle", "Haltane", "Sedley", "Greenley", "Valaya"]),
    "sospiro": ("Sospiro", ["Vibrato", "Accento", "Dolce Melodia", "Opera", "Muse", "Erba Pura Magica", "Il Padrino", "Cadenza", "Bel Canto", "Wardasina"]),
    "xerjoff": ("Xerjoff", ["Erba Pura", "Naxos", "Torino21", "Alexandria II", "40 Knots", "Renaissance", "Uden", "Accento", "Ivory Route", "More Than Words"]),
}


# mesma nota escrita de jeitos diferentes pelas fontes -> um nome só (para o menu de notas)
SINONIMOS = {
    "fava-tonka": "fava tonka", "fava-tonka tostada": "fava tonka tostada",
    "ambrox": "ambroxan", "âmbar-gris": "âmbar-cinzento",
    "folhas de violeta": "folha de violeta", "laranja-amarga": "laranja amarga",
    "pimenta-de-sichuan": "pimenta de sichuan", "oud (agarwood)": "oud", "óleo de agarwood": "oud",
    "labdano": "ládano", "cashmere": "madeira de cashmere",
    # nomes do Fragrantica Brasil -> forma já usada no site
    "agarwood (oud)": "oud", "âmbar cinzento": "âmbar-cinzento", "madeira de âmbar": "madeira ambarada",
    "pimenta rosa": "pimenta-rosa", "pimenta preta": "pimenta-preta", "madeira guaiac": "guaiaco",
    "pimenta jamaicana": "pimenta-da-jamaica", "pimenta malagueta": "pimenta-malagueta",
    "hortelã picante": "hortelã-pimenta", "raíz de orris": "raiz de íris", "algas marinhas": "alga marinha",
}


def slug(txt):
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def frascos():
    """lê id, url do frasco e cor da névoa de src/frascos.js"""
    js = open(os.path.join(RAIZ, "src", "frascos.js"), encoding="utf-8").read()
    saida = {}
    for m in re.finditer(r"id: '([a-z]+)'.*?url: '([^']+)'.*?cor_nevoa: '([^']+)'", js):
        saida[m.group(1)] = {"frasco": m.group(2), "cor_nevoa": m.group(3)}
    return saida


def esqueleto(sl, nome, perfumes):
    return {
        "marca": nome, "slug": sl, "site_oficial": "", "historia_marca": "", "fonte_historia_marca": "a revisar",
        "perfumes": [{
            "nome": p, "slug": slug(p), "campeao": i == 0, "historia": "", "fonte_historia": "a revisar",
            "piramide": {"topo": [], "coracao": [], "fundo": []}, "fonte_notas": "a revisar",
            "foto_recortada": "", "fonte_foto": "", "a_revisar": ["pesquisa pendente"],
        } for i, p in enumerate(perfumes)],
    }


def main():
    fr = frascos()
    marcas, faltando = [], []
    for sl, (nome, perfumes) in ROTEIRO.items():
        arq = os.path.join(MARCAS, sl + ".json")
        if os.path.exists(arq):
            dados = json.load(open(arq, encoding="utf-8"))
        else:
            dados = esqueleto(sl, nome, perfumes)
            faltando.append(sl)
        dados["slug"] = sl
        dados.update(fr.get(sl, {}))
        for p in dados["perfumes"]:
            # foto só entra se o arquivo existir de verdade
            if p.get("foto_recortada") and not os.path.exists(os.path.join(RAIZ, "public", p["foto_recortada"].lstrip("/"))):
                p.setdefault("a_revisar", []).append("foto não encontrada no projeto")
                p["foto_recortada"] = ""
            for k in ("topo", "coracao", "fundo"):
                notas = [SINONIMOS.get(n.strip().lower(), n.strip().lower()) for n in p["piramide"].get(k, []) if n.strip()]
                p["piramide"][k] = list(dict.fromkeys(notas))
        marcas.append(dados)
    json.dump({"marcas": marcas}, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    # resumo leve para a página inicial, o menu e o carrossel (o arquivo completo só carrega nas casas)
    resumo = [
        {"marca": m["marca"], "slug": m["slug"], "frasco": m.get("frasco", ""), "campeao": next((p for p in m["perfumes"] if p.get("campeao")), m["perfumes"][0])["nome"]}
        for m in marcas
    ]
    json.dump(resumo, open(os.path.join(os.path.dirname(SAIDA), "casas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    total = sum(len(m["perfumes"]) for m in marcas)
    print(f"ok: {len(marcas)} marcas, {total} perfumes -> {SAIDA}")
    if faltando:
        print("ainda sem pesquisa:", ", ".join(faltando))


main()
