"""Cor da foto oficial projetada em cada peça do frasco (mesmo método aprovado no Amouage, para as outras casas).

cf_ids(slug)      máscara de cada peça vista pela câmera da foto  -> texturas/foto/<slug>_ids*.png + <slug>.json
(fora do Blender) preparar_camadas.py <slug>: encaixa a máscara na foto e recorta uma camada limpa por peça
cf_aplica(slug)   material de cada peça = a camada dela, projetada de frente; o relevo e a forma são os do modelo

A foto cobre a parte de fora da peça. O que a foto não mostra (bico, gola debaixo da tampa) fica com o material 3D de
antes; peças que só se viam através do vidro (líquido, tubo) somem, porque o vidro já traz a imagem delas.
"""
import bpy, json, math, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
DIR = PASTA + r"\texturas\foto"
_g = {}
exec(open(PASTA + r"\camadas_config.py", encoding="utf-8").read(), _g)
FOTOS = _g["FOTOS"]
NS = bpy.app.driver_namespace


def _camera(slug):
    f, sc = FOTOS[slug], bpy.data.scenes["Scene"]
    cfg = NS["_cameras"][slug]
    cam = bpy.data.objects.get("Cam_Camadas") or bpy.data.objects.new("Cam_Camadas", bpy.data.cameras.new("Cam_Camadas"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    x0, y0, x1, y1 = f["corte"]; w, h = x1 - x0, y1 - y0
    el = math.radians(f.get("elev", cfg.get("ELEV", 0.0))); dist = cfg["DIST"]
    alvo = Vector((0, 0, cfg["ALVO_Z"]))
    cam.location = alvo + Vector((0, -math.cos(el), math.sin(el))) * dist
    cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24
    cam.data.lens = 24 * dist / (h * f["S"])
    cam.data.clip_start, cam.data.clip_end = 0.01, 50
    lado = max(w, h)                                    # shift é em fração do maior lado
    ya = f["yf"] - cfg["ALVO_Z"] / f["S"]               # linha da foto na altura do alvo
    cam.data.shift_x = -((f["cx"] - x0) - w / 2) / lado
    cam.data.shift_y = ((ya - y0) - h / 2) / lado
    return cam, w, h


def _pecas(slug):
    c = NS["_casas"]()[slug]
    return c, [o for o in bpy.data.collections[c["colecao"]].objects if o.type == "MESH" and not o.name.endswith("_Bico")
               and o.name != FOTOS[slug].get("recorte", {}).get("nome")]


def cf_ids(slug):
    sc = bpy.data.scenes["Scene"]; bpy.context.window.scene = sc
    f = FOTOS[slug]; c, pecas = _pecas(slug); cam, w, h = _camera(slug)
    r, v, sh = sc.render, sc.view_settings, sc.display.shading
    ant = (sc.camera, r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath,
           v.view_transform, v.exposure, sc.display.render_aa, r.image_settings.file_format, r.image_settings.color_mode)
    esconde = {o: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = o not in pecas
    ids = {}
    for i, o in enumerate(pecas):
        ids[o.name] = 10 * (i + 1); o.color = (10 * (i + 1) / 255, 0, 0, 1)
    try:
        sc.camera = cam; r.engine = "BLENDER_WORKBENCH"
        sh.light, sh.color_type = "FLAT", "OBJECT"
        sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
        sc.display.render_aa = "OFF"; r.film_transparent = True
        v.view_transform, v.exposure = "Raw", 0.0
        r.resolution_x, r.resolution_y, r.resolution_percentage = w * f["k"], h * f["k"], 100
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        for suf, fora in (("", []), ("_semtampa", c["tampa"])):
            for n in fora:
                bpy.data.objects[n].hide_render = True
            r.filepath = DIR + f"\\{slug}_ids{suf}.png"
            bpy.ops.render.render(write_still=True)
    finally:
        for o, e in esconde.items():
            o.hide_render = e
        (sc.camera, r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath,
         v.view_transform, v.exposure, sc.display.render_aa, r.image_settings.file_format, r.image_settings.color_mode) = ant
    json.dump(dict(ids=ids, tampa=c["tampa"]), open(DIR + f"\\{slug}_ids.json", "w"), indent=1)
    print("ids", slug, w, h, ids)


def _material(nome, arquivo, topo=None):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new
    img = bpy.data.images.load(os.path.join(DIR, arquivo), check_existing=True); img.reload()
    uv = N("ShaderNodeUVMap"); uv.uv_map = "Foto"
    tex = N("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Cubic"; tex.extension = "EXTEND"
    L(uv.outputs[0], tex.inputs["Vector"])
    em = N("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2 ** 0.8     # desfaz a exposição de -0,8 da cena
    L(tex.outputs["Color"], em.inputs["Color"])
    out = N("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"])
    return m


def _recorte(slug, f, c, cam, sc):
    """Folha curva com a cor e a transparência da foto: cada ponto fica na linha de visão do pixel dele."""
    rc = f["recorte"]; velho = bpy.data.objects.get(rc["nome"])
    if velho:
        bpy.data.objects.remove(velho, do_unlink=True)
    x0, y0, x1, y1 = f["corte"]; W, H = x1 - x0, y1 - y0
    xs, ys = [p[0] for p in rc["pontos"]], [p[1] for p in rc["pontos"]]
    ax, bx, ay, by = min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]        # cantos: sup. dir., inf. dir., inf. esq., sup. esq.
    o_, NX, NY = cam.matrix_world.translation, 12, 60
    vs, uvs = [], []
    corpo = bpy.data.objects[f["grupos"]["corpo"][0]]; inv = corpo.matrix_world.inverted()
    for j in range(NY + 1):
        for i in range(NX + 1):
            u, v = (ax + (bx - ax) * i / NX - x0) / W, 1 - (ay + (by - ay) * j / NY - y0) / H
            d = fr[2].lerp(fr[1], u).lerp(fr[3].lerp(fr[0], u), v) - o_
            y = -0.02
            for _ in range(12):
                p = o_ + d * ((y - o_.y) / d.y)
                t = rc["fundo"]
                for (za, ya), (zb, yb) in zip(t, t[1:]):
                    if za <= p.z <= zb:
                        y = ya + (yb - ya) * (p.z - za) / (zb - za)
                ok, hit, _n, _i = corpo.ray_cast(inv @ Vector((p.x, -0.2, p.z)), Vector((0, 1, 0)))
                if ok:                                    # sempre por fora do corpo
                    y = min(y, hit.y - 0.0012)
            vs.append(o_ + d * ((y - o_.y) / d.y)); uvs.append((u, v))
    n = NX + 1
    me = bpy.data.meshes.new(rc["nome"])
    me.from_pydata(vs, [], [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(NY) for i in range(NX)])
    lay = me.uv_layers.new(name="Foto")
    for l in me.loops:
        lay.data[l.index].uv = uvs[l.vertex_index]
    m = _material(f"CF_{slug}_recorte", f"{slug}_recorte.png")
    nt = m.node_tree; tipo = lambda t: next(x for x in nt.nodes if x.type == t)
    mx, tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tipo("TEX_IMAGE").outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(tipo("EMISSION").outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], tipo("OUTPUT_MATERIAL").inputs["Surface"])
    me.materials.append(m)
    bpy.data.collections[c["colecao"]].objects.link(bpy.data.objects.new(rc["nome"], me))


def _pe_de_vidro(m, f):
    """Pé de vidro: a foto (tirada no branco) multiplica o que está atrás, em vez de tapar."""
    nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; tipo = lambda t: next(x for x in nt.nodes if x.type == t)
    h = f["corte"][3] - f["corte"][1]; v0 = 1 - (f["base"] - f["corte"][1]) / h
    sep = N("ShaderNodeSeparateXYZ"); L(tipo("UVMAP").outputs[0], sep.inputs[0])
    mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = v0 + 10 / h, v0 - 14 / h
    mr.inputs["To Max"].default_value = f.get("vidro", 0.34)
    L(sep.outputs["Y"], mr.inputs["Value"])
    tr, tr1, mx, mx1, geo = N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeMixShader"), N("ShaderNodeNewGeometry")
    L(tipo("TEX_IMAGE").outputs["Color"], tr.inputs["Color"])
    L(mr.outputs["Result"], mx.inputs[0]); L(tipo("EMISSION").outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(geo.outputs["Backfacing"], mx1.inputs[0]); L(mx.outputs[0], mx1.inputs[1]); L(tr1.outputs[0], mx1.inputs[2])
    L(mx1.outputs[0], tipo("OUTPUT_MATERIAL").inputs["Surface"])


def cf_aplica(slug):
    f = FOTOS[slug]; c, pecas = _pecas(slug); cam, w, h = _camera(slug)
    d = json.load(open(DIR + f"\\{slug}.json"))
    sc = bpy.data.scenes["Scene"]; r = sc.render
    ant = (r.resolution_x, r.resolution_y)
    r.resolution_x, r.resolution_y = w * f["k"], h * f["k"]
    bpy.context.view_layer.update()
    s, tx, ty = d["encaixe"]                             # px do modelo -> px da foto
    W, H = w * f["k"], h * f["k"]
    for o in pecas:
        modo = d["pecas"][o.name]
        if modo == "some":
            o.hide_render = True; o["cf_some"] = True
            continue
        if modo == "fica":
            continue
        o.hide_render = False
        me = o.data; mw = o.matrix_world
        lay = me.uv_layers.get("Foto") or me.uv_layers.new(name="Foto")
        uv = []
        for v in me.vertices:
            p = world_to_camera_view(sc, cam, mw @ v.co)
            uv.append(((s * p.x * W + tx) / W, 1 - (s * (1 - p.y) * H + ty) / H))
        for l in me.loops:
            lay.data[l.index].uv = uv[l.vertex_index]
        m = _material(f"CF_{slug}_{modo}", f"{slug}_{modo}.jpg")
        desvio = f.get({"corpo": "ombro", "tampa": "topo"}.get(modo, ""), 0)
        if desvio:
            yf, yt = min(v.co.y for v in me.vertices), max(v.co.y for v in me.vertices)
            zm = (min(v.co.z for v in me.vertices) + max(v.co.z for v in me.vertices)) / 2
            for p_ in me.polygons:
                if p_.normal.z > 0.3 and p_.center.z > zm:
                    for li in p_.loop_indices:
                        t_ = max(0.0, min(1.0, (me.vertices[me.loops[li].vertex_index].co.y - yf) / (yt - yf) * 1.6 - 0.12))
                        lay.data[li].uv[1] -= t_ * desvio / h
        if modo == "corpo" and "base" in f:
            _pe_de_vidro(m, f)
        if f.get("so_laterais") and modo == "tampa":                         # a face de cima continua com o material que já tinha
            if m.name not in me.materials:
                me.materials.append(m)
            i_ = list(me.materials).index(m)
            for p_ in me.polygons:
                if (mw.to_3x3() @ p_.normal).z < 0.99:
                    p_.material_index = i_
            continue
        me.materials.clear(); me.materials.append(m)
        if "topo_liso" in f and modo == "corpo":         # platô de cima: a foto não mostra; material 3D liso
            me.materials.append(bpy.data.materials[f["topo_liso"]])
            for p_ in me.polygons:
                p_.material_index = int((mw.to_3x3() @ p_.normal).z > 0.99)
        else:
            for p_ in me.polygons:
                p_.material_index = 0
        o.visible_shadow = True
    if "bico" in f:                                      # bico menos estourado pela luz desta casa
        o = next(x for x in bpy.data.collections[c["colecao"]].objects if x.name.endswith("_Bico"))
        for i_, mb in enumerate(o.data.materials):
            if mb.name.startswith("Bico_Furo"):
                continue
            base = bpy.data.materials[mb.name.split("__")[0]]; nome = f"{base.name}__{slug}"
            velho = bpy.data.materials.get(nome); novo = velho or base.copy(); novo.name = nome
            pb = next(n for n in base.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); pn = next(n for n in novo.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            pn.inputs["Base Color"].default_value = [v * f["bico"] for v in list(pb.inputs["Base Color"].default_value)[:3]] + [1]
            o.data.materials[i_] = novo
    if "recorte" in f:
        _recorte(slug, f, c, cam, sc)
    r.resolution_x, r.resolution_y = ant
    print("aplicado", slug, d["pecas"])


def cf_initio():
    """Initio, antes de cf_ids: centraliza tampa, colarinho e bico (na foto de frente estão no meio do corpo), clareia a
    placa e o colarinho para o tom da foto."""
    ob = bpy.data.objects
    tampa = ob["IN_Tampa"]; bpy.context.view_layer.update()
    xs = [(tampa.matrix_world @ v.co).x for v in tampa.data.vertices]
    dx = -(min(xs) + max(xs)) / 2
    for n in ("IN_Tampa", "IN_Colarinho", "IN_Bico"):
        ob[n].location.x += dx
    m = bpy.data.materials["IN_FotoProjetada"]; nt = m.node_tree
    tipo = lambda nt, t: next(x for x in nt.nodes if x.type == t)
    cor = next(l.from_socket for l in nt.links if l.to_node.type == "BSDF_PRINCIPLED" and l.to_socket.name == "Base Color")
    em = next((x for x in nt.nodes if x.type == "EMISSION"), None) or nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2 ** 0.8
    nt.links.new(cor, em.inputs["Color"]); nt.links.new(em.outputs[0], tipo(nt, "OUTPUT_MATERIAL").inputs["Surface"])

    def tingir(m2, entrada, fator):
        n2 = m2.node_tree
        l = next(l for l in n2.links if l.to_node.type == entrada[0] and l.to_socket.name == entrada[1])
        if l.from_node.name == "CF_Tinta":
            l.from_node.inputs[1].default_value = fator; return
        vm = n2.nodes.new("ShaderNodeVectorMath"); vm.name = "CF_Tinta"; vm.operation = "MULTIPLY"
        de, para = l.from_socket, l.to_socket
        n2.links.new(de, vm.inputs[0]); vm.inputs[1].default_value = fator; n2.links.new(vm.outputs[0], para)
    pl = bpy.data.materials.get("IN_PlacaFoto") or m.copy(); pl.name = "IN_PlacaFoto"
    tingir(pl, ("EMISSION", "Color"), (1.44, 2.2, 5.0))                     # reflexo creme da placa na foto de frente
    tingir(bpy.data.materials["IN_ColarGravado"], ("BSDF_PRINCIPLED", "Base Color"), (0.70, 0.66, 0.86))
    me = tampa.data
    if pl.name not in me.materials:
        me.materials.append(pl)
    for p in me.polygons:
        if (tampa.matrix_world.to_3x3() @ p.normal).z > 0.99:
            p.material_index = list(me.materials).index(pl)
    print("initio: deslocamento", round(dx * 1000, 2), "mm")


def cf_ver(slug, esc=60, am=16):
    """Prévia rápida na vitrine do site -> previas/cfv_<slug>.png"""
    NS["vitrine"](slug, render=False)
    sc = bpy.data.scenes["Vitrine"]; r = sc.render
    ant = (r.resolution_percentage, sc.cycles.samples, r.filepath, r.use_border)
    r.resolution_percentage, sc.cycles.samples, r.use_border = esc, am, False
    r.filepath = PASTA + f"\\previas\\cfv_{slug}.png"
    bpy.ops.render.render(write_still=True, scene="Vitrine")
    r.resolution_percentage, sc.cycles.samples, r.filepath, r.use_border = ant
    print("prévia na vitrine:", slug, sc.name)


NS["cf_ids"], NS["cf_aplica"], NS["cf_ver"], NS["cf_initio"] = cf_ids, cf_aplica, cf_ver, cf_initio
print("camadas_foto pronto")
