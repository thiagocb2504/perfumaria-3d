"""Bicos (atomizadores) debaixo das tampas, para a borrifada da fase 4.

Fotos sem tampa encontradas (Bing Imagens, só estudo):
  Amouage (Interlude Man, mesmo frasco da linha masculina): anel de crimpagem dourado + botão dourado com furo na frente
  Byredo (Bal d'Afrique): anel prateado largo e baixo + botão prateado
  Creed Aventus Cologne (tester): anel prateado com frisos + botão prateado
  Maison Crivelli: a válvula já estava modelada (só falta o botão)
Sem foto sem tampa (modelo padrão seguindo o design de cada frasco): BDK, Initio, MFK, Nishane, Parfums de Marly, Sospiro, Xerjoff.

Cada bico = anel (crimpagem no gargalo) + botão (atuador) com o furo virado para a esquerda (-X),
lado para onde a borrifada sai no site. Medidas em mm, a partir da base da tampa de cada frasco.
Rodar dentro do Blender com exec(); cria <prefixo>_Bico na coleção de cada frasco.
"""
import bpy, bmesh, math

MM = 0.001
SEG = 48

# coleção: (prefixo, z da base em mm, anel (raio, altura) ou None, botão (raio, altura), acabamento)
BICOS = {
    "Amouage_Jubilation40": ("J40", 103.6, (9.6, 12.5), (7.2, 8.5), "ouro"),
    "BDK_GrisCharnel": ("GC", 99.9, (9.5, 9.0), (7.0, 8.0), "preto"),
    "Byredo_RoseNoMansLand": ("BY", 51.7, (9.8, 3.2), (6.6, 10.5), "prata"),
    "Creed_AventusCologne": ("CR", 89.3, (6.4, 10.5), (5.0, 7.5), "prata"),   # cabe na tampa (meia-espessura 8,9 mm)
    "Crivelli_OudMaracuja": ("MC", 74.4, (8.8, 5.5), (6.4, 7.5), "prata"),
    "Initio_OudForGreatness": ("IN", 91.3, None, (7.0, 7.5), "ouro"),
    "MFK_BaccaratRouge540": ("MFK", 71.7, (9.0, 1.6), (7.0, 7.5), "ouro"),
    "Nishane_Hacivat": ("NI", 72.0, (10.0, 10.5), (7.5, 8.5), "ouro"),
    "PdM_Delina": ("PDM", 100.7, (9.5, 7.5), (7.0, 7.5), "prata"),
    "Sospiro_Vibrato": ("SOS", 111.2, (10.0, 10.5), (7.5, 8.5), "ouro"),
    "Xerjoff_ErbaPura": ("XJ", 90.2, (10.0, 10.5), (7.5, 8.5), "ouro"),
}

CORES = {
    "ouro": ((1.0, 0.77, 0.42), 1.0, 0.18),
    "prata": ((0.92, 0.92, 0.93), 1.0, 0.12),
    "preto": ((0.01, 0.01, 0.01), 0.0, 0.15),
}


def material(nome, cor, metal, rug):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*cor, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rug
    return m


def torno(bm, perfil, z0):
    """sólido de revolução a partir de (raio, altura) em mm, de baixo para cima, fechado em cima e embaixo."""
    aneis = []
    for r, z in perfil:
        aneis.append([bm.verts.new((r * MM * math.cos(2 * math.pi * k / SEG), r * MM * math.sin(2 * math.pi * k / SEG), (z0 + z) * MM))
                      for k in range(SEG)])
    for a, b in zip(aneis, aneis[1:]):
        for k in range(SEG):
            bm.faces.new([a[k], a[(k + 1) % SEG], b[(k + 1) % SEG], b[k]])
    bm.faces.new(list(reversed(aneis[0])))
    bm.faces.new(aneis[-1])


def criar(colecao, prefixo, z0, anel, botao, acab):
    col = bpy.data.collections[colecao]
    for o in [o for o in col.objects if o.name.startswith(prefixo + "_Bico")]:
        bpy.data.objects.remove(o, do_unlink=True)
    # centro do gargalo = centro da base da tampa (no Initio a tampa não fica no zero)
    from mathutils import Vector
    tampa = col.objects[prefixo + "_Tampa"]
    cs = [tampa.matrix_world @ Vector(c) for c in tampa.bound_box]
    cx = (min(c.x for c in cs) + max(c.x for c in cs)) / 2 / MM
    cy = (min(c.y for c in cs) + max(c.y for c in cs)) / 2 / MM

    m_metal = material("Bico_" + acab, *CORES[acab])
    m_furo = material("Bico_Furo", (0.02, 0.02, 0.02), 0.0, 0.6)
    bm = bmesh.new()
    z = 0.0
    if anel:
        ra, ha = anel
        # anel de crimpagem: aba um pouco mais larga embaixo, corpo liso, borda arredondada em cima
        torno(bm, [(ra + 0.4, 0), (ra + 0.4, 0.9), (ra, 1.1), (ra, ha - 0.6), (ra - 0.4, ha), (ra - 1.6, ha)], z0)
        z = ha + 0.3
    rb, hb = botao
    # botão (atuador): cilindro com quina arredondada em cima
    torno(bm, [(rb - 0.3, z), (rb, z + 0.3), (rb, z + hb - 0.8), (rb - 0.35, z + hb - 0.15), (rb - 1.0, z + hb), (0.01, z + hb)], z0)
    n_metal = len(bm.faces)
    # furo do spray: disco escuro na lateral esquerda (-X), no meio do botão
    zf, rf = z0 + z + hb * 0.55, 0.75
    centro = bm.verts.new((-(rb + 0.05) * MM, 0, zf * MM))
    borda = [bm.verts.new((-(rb + 0.05) * MM, rf * MM * math.cos(2 * math.pi * k / 16), (zf + rf * math.sin(2 * math.pi * k / 16)) * MM)) for k in range(16)]
    for k in range(16):
        bm.faces.new([centro, borda[(k + 1) % 16], borda[k]])
    bm.normal_update()

    me = bpy.data.meshes.new(prefixo + "_Bico")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m_metal)
    me.materials.append(m_furo)
    for i, p in enumerate(me.polygons):
        p.use_smooth = i < n_metal
        p.material_index = 0 if i < n_metal else 1
    ob = bpy.data.objects.new(prefixo + "_Bico", me)
    ob.location = (cx * MM, cy * MM, 0)
    col.objects.link(ob)
    # ponto de saída do spray (em mm), guardado no objeto para a exportação
    ob["bocal_mm"] = (cx - rb - 0.1, cy, zf)
    return ob


_SO = globals().get("SO_BICOS")       # opcional: só estas coleções (as outras ficam como estão)
for colecao, (prefixo, z0, anel, botao, acab) in BICOS.items():
    if _SO and colecao not in _SO:
        continue
    ob = criar(colecao, prefixo, z0, anel, botao, acab)
    print(colecao, "->", ob.name, "bocal", tuple(round(v, 1) for v in ob["bocal_mm"]))

# peças que saem junto com a tampa (exportadas como o nó "Tampa" no GLB)
TAMPAS = {
    "Amouage_Jubilation40": ["J40_Tampa", "J40_Safira", "J40_SafiraAro"],
    "BDK_GrisCharnel": ["GC_Tampa"],
    "Byredo_RoseNoMansLand": ["BY_Tampa"],
    "Creed_AventusCologne": ["CR_Tampa"],
    "Crivelli_OudMaracuja": ["MC_Tampa"],
    "Initio_OudForGreatness": ["IN_Tampa"],
    "MFK_BaccaratRouge540": ["MFK_Tampa"],
    "Nishane_Hacivat": ["NI_Tampa", "NI_Aba", "NI_Disco"],
    "PdM_Delina": ["PDM_Tampa", "PDM_Botao", "PDM_BaseTampa"],
    "Sospiro_Vibrato": ["SOS_Tampa", "SOS_Cupula"],
    "Xerjoff_ErbaPura": ["XJ_Tampa"],
}
