"""Exporta uma coleção de frasco como GLB otimizado para o site.

Uso dentro do Blender: definir COLECAO e ARQUIVO (nome do .glb) e rodar com exec().
- Copia os objetos, aplica modificadores e junta as peças (menos chamadas de desenho).
- Objetos com cor por vértice (degradê) ficam separados, para o degradê não vazar para outras peças.
- Salva em blender/modelos/ (fora do Git; o site mostra os frascos por imagens, não pelo GLB).
- Fase 4: se TAMPA (lista de nomes) for definida, essas peças viram um nó separado "Tampa" (o site tira a tampa)
  e o ponto de saída do spray (propriedade bocal_mm do objeto *_Bico) vira um nó vazio "Bocal".
"""
import bpy, os

PROJETO = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d"
COLECAO = globals().get("COLECAO")
ARQUIVO = globals().get("ARQUIVO")
TAMPA = set(globals().get("TAMPA") or [])
destino = os.path.join(PROJETO, "blender", "modelos")
os.makedirs(destino, exist_ok=True)

col = bpy.data.collections[COLECAO]
bpy.ops.object.select_all(action="DESELECT")

# 1) cópias com modificadores aplicados
copias = []
for ob in col.objects:
    if ob.type not in {"MESH", "CURVE", "FONT"}:
        continue
    c = ob.copy()
    c.data = ob.data.copy()
    c["_orig"] = ob.name
    bpy.context.scene.collection.objects.link(c)
    copias.append(c)
for c in copias:
    c.select_set(True)
bpy.context.view_layer.objects.active = copias[0]
bpy.ops.object.convert(target="MESH")

# 2) separa a tampa e quem tem cor por vértice; junta o resto num objeto só
pecas_tampa = [c for c in copias if c.get("_orig") in TAMPA]
copias_corpo = [c for c in copias if c not in pecas_tampa]
com_cor = [c for c in copias_corpo if len(c.data.color_attributes) > 0]
sem_cor = [c for c in copias_corpo if c not in com_cor]
bpy.ops.object.select_all(action="DESELECT")
for c in sem_cor:
    c.select_set(True)
bpy.context.view_layer.objects.active = sem_cor[0]
bpy.ops.object.join()
juntos = bpy.context.active_object
juntos.name = COLECAO
for c in com_cor:
    c.name = COLECAO + "_Degrade"
extras = []
if pecas_tampa:
    bpy.ops.object.select_all(action="DESELECT")
    for c in pecas_tampa:
        c.select_set(True)
    bpy.context.view_layer.objects.active = pecas_tampa[0]
    bpy.ops.object.join()
    tampa = bpy.context.active_object
    tampa.name = "Tampa"
    extras.append(tampa)
    bico = next((o for o in col.objects if o.name.endswith("_Bico")), None)
    if bico is not None:
        bocal = bpy.data.objects.new("Bocal", None)
        bocal.location = tuple(v * 0.001 for v in bico["bocal_mm"])
        bpy.context.scene.collection.objects.link(bocal)
        extras.append(bocal)

# 3) exporta só essas peças
bpy.ops.object.select_all(action="DESELECT")
finais = [juntos] + com_cor + extras
for c in finais:
    c.select_set(True)
caminho = os.path.join(destino, ARQUIVO)
bpy.ops.export_scene.gltf(
    filepath=caminho,
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_materials="EXPORT",
    export_image_format="AUTO",
    export_cameras=False,
    export_lights=False,
    export_animations=False,
    export_draco_mesh_compression_enable=False,
)

# 4) limpa as cópias
for c in finais:
    bpy.data.objects.remove(c, do_unlink=True)
print("exportado:", caminho, round(os.path.getsize(caminho) / 1024), "KB")
