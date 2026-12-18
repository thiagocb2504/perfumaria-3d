"""Acabamentos finos dos frascos: textura e relevo tirados das próprias fotos oficiais (rótulos, gravações,
placas) e micro-superfície dos materiais (grão do papel, casca da laca, veludo, cetim, micro-riscos do metal).
Tudo sutil: de perto parece material de verdade; de longe não muda o desenho aprovado.

Rodar dentro do Blender depois dos scripts dos frascos. É idempotente: os nós criados aqui têm o rótulo
"acab" e são refeitos a cada execução. ACAB_SO = ["MFK_Rotulo", ...] limita a alguns materiais (testes).
Distâncias de relevo em metros (o frasco tem ~10 cm): 0,00005 = 0,05 mm.
"""
import bpy

G = globals()
SO = G.get("ACAB_SO")
ESCALA = float(G.get("ACAB_ESCALA", 1.0))          # multiplica todas as forças (ajuste geral)


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def limpar(m):
    nt = m.node_tree
    p0 = bsdf(m)
    if "acab_normal_orig" not in m:      # guarda a normal original ANTES de mexer (mapa de normal do frasco)
        ls = p0.inputs["Normal"].links
        m["acab_normal_orig"] = [ls[0].from_node.name, ls[0].from_socket.name] if ls else []
    for n in [n for n in nt.nodes if n.label == "acab"]:
        nt.nodes.remove(n)
    # restaura a normal original (guardada na primeira vez)
    p = bsdf(m)
    orig = m.get("acab_normal_orig")
    for l in list(p.inputs["Normal"].links):
        nt.links.remove(l)
    if orig:
        n = nt.nodes.get(orig[0])
        if n:
            nt.links.new(n.outputs[orig[1]], p.inputs["Normal"])


def no(nt, tipo):
    n = nt.nodes.new(tipo)
    n.label = "acab"
    return n


def normal_atual(m):
    """Socket que hoje alimenta a Normal do BSDF (mapa de normal existente), para encadear o relevo."""
    p = bsdf(m)
    if "acab_normal_orig" not in m:
        ls = p.inputs["Normal"].links
        m["acab_normal_orig"] = [ls[0].from_node.name, ls[0].from_socket.name] if ls else []
    orig = m["acab_normal_orig"]
    if orig:
        n = m.node_tree.nodes.get(orig[0])
        return n.outputs[orig[1]] if n else None
    return None


def bump(m, altura, forca, dist):
    nt = m.node_tree
    b = no(nt, "ShaderNodeBump")
    b.inputs["Strength"].default_value = forca * ESCALA
    b.inputs["Distance"].default_value = dist
    nt.links.new(altura, b.inputs["Height"])
    base = normal_atual(m)
    if base is not None:
        nt.links.new(base, b.inputs["Normal"])
    nt.links.new(b.outputs["Normal"], bsdf(m).inputs["Normal"])
    return b


def tex_imagem(m, nome_img):
    return next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith(nome_img)), None)


def ruido(m, escala, detalhe=8, rug=0.6, vetor="Object", dim="3D"):
    nt = m.node_tree
    tc = no(nt, "ShaderNodeTexCoord")
    r = no(nt, "ShaderNodeTexNoise")
    r.noise_dimensions = dim
    r.inputs["Scale"].default_value = escala
    r.inputs["Detail"].default_value = detalhe
    r.inputs["Roughness"].default_value = rug
    nt.links.new(tc.outputs[vetor], r.inputs["Vector"])
    return r


def soma(m, a, b, fa=1.0, fb=1.0):
    nt = m.node_tree
    ma = no(nt, "ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"
    nt.links.new(a, ma.inputs[0]); ma.inputs[1].default_value = fa
    mb = no(nt, "ShaderNodeMath"); mb.operation = "MULTIPLY"
    nt.links.new(b, mb.inputs[0]); mb.inputs[1].default_value = fb
    nt.links.new(mb.outputs[0], ma.inputs[2])
    return ma.outputs[0]


def luminancia(m, tex):
    nt = m.node_tree
    bw = no(nt, "ShaderNodeRGBToBW")
    nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
    return bw.outputs[0]


def rugosidade_variada(m, amp, escala):
    """Micro-variação da rugosidade (marcas de uso/polimento): o reflexo deixa de ser perfeito demais."""
    nt = m.node_tree
    p = bsdf(m)
    if p.inputs["Roughness"].links:
        return
    base = p.inputs["Roughness"].default_value
    r = ruido(m, escala, 6, 0.55)
    mr = no(nt, "ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.0, base - amp)
    mr.inputs["To Max"].default_value = base + amp
    nt.links.new(r.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], p.inputs["Roughness"])


# ---------- receitas por tipo de superfície ----------
def papel(m, img=None, letras=0.0, mascara_metal=None):
    """Grão de papel (fibras finas) + relevo das letras/arte tiradas da imagem do rótulo (hot stamping)."""
    g = ruido(m, 2400, 10, 0.7)
    h = g.outputs["Fac"]
    f = 0.12
    if img and letras:
        t = tex_imagem(m, img)
        if t:
            lum = luminancia(m, t)
            if mascara_metal:   # canal azul do mapa metal/rugosidade = onde é dourado -> esse é o relevo
                tm = tex_imagem(m, mascara_metal)
                sep = no(m.node_tree, "ShaderNodeSeparateColor")
                m.node_tree.links.new(tm.outputs["Color"], sep.inputs["Color"])
                lum = sep.outputs["Blue"]
            h = soma(m, h, lum, 0.15, letras)
            f = 0.35
    bump(m, h, f, 0.00006)


def laca(m, forca=0.06):
    """Casca de laca (orange peel) bem leve: o reflexo ondula muito pouco, como pintura de verdade."""
    r = ruido(m, 220, 3, 0.4)
    bump(m, r.outputs["Fac"], forca, 0.00008)
    rugosidade_variada(m, 0.02, 90)


def metal_polido(m, amp=0.025):
    rugosidade_variada(m, amp, 140)
    r = ruido(m, 3000, 4, 0.5)
    bump(m, r.outputs["Fac"], 0.03, 0.00002)


def gravura(m, img, forca=0.5, dist=0.00012, inverter=False):
    """Relevo de medalhas, placas e brasões a partir da própria imagem (claro = alto, como metal estampado)."""
    t = tex_imagem(m, img)
    if not t:
        return
    lum = luminancia(m, t)
    if inverter:
        inv = no(m.node_tree, "ShaderNodeMath"); inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        m.node_tree.links.new(lum, inv.inputs[1]); lum = inv.outputs[0]
    bump(m, lum, forca, dist)
    rugosidade_variada(m, 0.03, 160)


def couro(m, img):
    """Faixa da Creed: o veio do couro/tecido vem da própria foto, com um grão fino por cima."""
    t = tex_imagem(m, img)
    g = ruido(m, 900, 8, 0.65)
    h = soma(m, luminancia(m, t), g.outputs["Fac"], 1.0, 0.25) if t else g.outputs["Fac"]
    bump(m, h, 0.45, 0.0001)


def veludo(m):
    """Sospiro: frasco revestido de veludo (flocado). A cor e o brilho de borda são os do modelo aprovado;
    aqui entra só a textura fina das fibras."""
    r = ruido(m, 5000, 6, 0.8)
    bump(m, r.outputs["Fac"], 0.2, 0.00004)


def cetim(m):
    """Amouage: revestimento acetinado dourado com grão metálico fino."""
    r = ruido(m, 1800, 6, 0.6)
    bump(m, r.outputs["Fac"], 0.08, 0.00003)
    rugosidade_variada(m, 0.04, 120)


RECEITAS = {
    # MFK: papel vermelho com o dourado em hot stamping (relevo só onde é ouro) e ouro com micro-riscos
    "MFK_Rotulo": lambda m: papel(m, "mfk_rotulo.png", 1.0, "mfk_rotulo_mr"),
    "MFK_TampaOuro": lambda m: rugosidade_variada(m, 0.03, 120),
    "MFK_GolaOuro": metal_polido,
    # Crivelli: papel com padrão de losangos gravado (vem da foto) e aço escovado
    "MC_Rotulo": lambda m: papel(m, "mc_rotulo.png", 0.6),
    "MC_PrataPolida": metal_polido,
    # Byredo: papel liso, laca preta brilhante
    "BY_Rotulo": lambda m: papel(m, "by_rotulo.png", 0.25),
    "BY_PretoLaca": lambda m: laca(m, 0.05),
    "BY_Prata": metal_polido,
    # Amouage: cetim dourado, medalha e sol estampados, ouro polido
    "J40_OuroCetim": cetim,
    "J40_MedalhaGravura": lambda m: gravura(m, "j40_medalha.png", 0.6),
    "J40_SolGravura": lambda m: gravura(m, "j40_sol.png", 0.6),
    "J40_OuroPolido": metal_polido,
    # Creed: faixa de couro, placa metálica gravada, cromo
    "CR_Faixa": lambda m: couro(m, "cr_faixa.png"),
    "CR_Placa": lambda m: gravura(m, "cr_placa.png", 0.35, 0.00006),
    "CR_Cromo": lambda m: metal_polido(m, 0.015),
    # BDK: papel e laca preta
    "GC_Rotulo": lambda m: papel(m, "gc_rotulo.png", 0.2),
    "GC_PretoLaca": lambda m: laca(m, 0.05),
    # Initio: ouro do desenho levemente em relevo (silk-screen dourado), colar recartilhado já tem relevo
    "IN_FotoProjetada": lambda m: gravura(m, "in_foto.png", 0.25, 0.00005),
    # Nishane: laca creme, disco gravado no topo da tampa, ouro polido
    "NI_PinturaCreme": lambda m: laca(m, 0.05),
    "NI_Disco": lambda m: gravura(m, "ni_disco.png", 0.5),
    "NI_Ouro": metal_polido,
    # PdM: o relevo barroco já existe; só a micro-superfície do vidro laqueado e do cromo
    "PDM_VidroRosa": lambda m: rugosidade_variada(m, 0.03, 120),
    "PDM_Cromo": metal_polido,
    # Sospiro: veludo verde, placa oval gravada, coroa dourada estampada
    "SOS_Veludo": veludo,
    "SOS_Placa": lambda m: gravura(m, "sos_placa_cor.png", 0.45),
    "SOS_OuroTampa": lambda m: gravura(m, "sos_tampa_cor.png", 0.3, 0.00008),
    # Xerjoff: laca turquesa, placa com o X em relevo, tampa dourada
    "XJ_LacaTurquesa": lambda m: laca(m, 0.06),
    "XJ_Placa": lambda m: gravura(m, "xj_placa_cor.png", 0.6),
    "XJ_Tampa": lambda m: gravura(m, "xj_tampa_cor.png", 0.3, 0.00008),
}

feitos = []
for nome, receita in RECEITAS.items():
    if SO and nome not in SO:
        continue
    m = bpy.data.materials.get(nome)
    if not m or not m.use_nodes:
        continue
    limpar(m)
    receita(m)
    feitos.append(nome)
print("acabamentos:", len(feitos), "materiais")
