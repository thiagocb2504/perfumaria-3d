"""Funções de trabalho registradas no Blender (bpy.app.driver_namespace), para usar entre uma chamada e outra.
Rodar uma vez por sessão do Blender: exec(open(<pasta>/ferramentas.py).read(), {"__name__": "f"})

  previa(slug, vistas=("frente",), arquivo=None, **ajustes)   prévia com a luz aprovada da casa (cena "Scene")
  perto(slug, alvo_z, lente, arquivo)                           close-up de frente (para ver textura/relevo)
  acabar(so=None)                                               aplica acabamentos.py
"""
import bpy, os, time

P = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
D = P + r"\previas"


def _casas():
    g = {"__name__": "vc"}
    exec(open(P + r"\vitrine_casas.py", encoding="utf-8").read(), g)
    return g["CASAS"]


# câmera de frente das prévias aprovadas (alvo e lente de cada casa)
CAMERAS = {
    "mfk": dict(ALVO_Z=0.0444, DIST=1.0, LENTE=290),
    "crivelli": dict(ALVO_Z=0.0464, DIST=1.484, LENTE=376),
    "byredo": dict(ALVO_Z=0.042, DIST=0.75, LENTE=200, ELEV=3.4),
    "amouage": dict(ALVO_Z=0.0684, DIST=1.0, LENTE=246),
    "creed": dict(ALVO_Z=0.0617, DIST=0.93, LENTE=200, ELEV=2.0),
    "bdk": dict(ALVO_Z=0.066, DIST=1.0, LENTE=200),
    "initio": dict(ALVO_Z=0.054, DIST=0.85, LENTE=200, ELEV=7.0),
    "nishane": dict(ALVO_Z=0.0573, DIST=1.0, LENTE=235),
    "pdm": dict(ALVO_Z=(1223.5 - 763) * 1.377e-4, DIST=1.0, LENTE=212),
    "sospiro": dict(ALVO_Z=(1036.5 - 551) * 1.596e-4, DIST=1.0, LENTE=174),
    "xerjoff": dict(ALVO_Z=(1482 - 805) * 1.005e-4, DIST=1.0, LENTE=265),
}


def protegido(fn):
    """Roda uma prévia na cena 'Scene' sem estragar a vitrine (previa.py mexe em hide_render de coleções)."""
    cols = {c.name: c.hide_render for c in bpy.data.collections}
    obs = {o.name: o.hide_render for o in bpy.data.objects if o.name.startswith(("PrevX_", "Prev_"))}
    janela = bpy.context.window.scene
    bpy.context.window.scene = bpy.data.scenes["Scene"]
    try:
        fn()
    finally:
        for n, v in cols.items():
            bpy.data.collections[n].hide_render = v
        for n, v in obs.items():
            bpy.data.objects[n].hide_render = v
        bpy.context.window.scene = janela


def previa(slug, vistas=("frente",), arquivo=None, **aj):
    c = _casas()[slug]
    g = dict(__name__="p", COLECAO=c["colecao"], VISTAS=list(vistas), AMOSTRAS=40, ESCALA=60, FILTRO=0.8, ELEV=0.0)
    g.update({k: v for k, v in c["luz"].items()})
    g.update(CAMERAS.get(slug, {}))
    g.update(aj)
    t = time.time()
    protegido(lambda: exec(open(P + r"\previa.py", encoding="utf-8").read(), g))
    if arquivo:
        for v in vistas:
            src = os.path.join(D, f"{c['colecao']}_{v}.png")
            dst = os.path.join(D, arquivo.replace("{v}", v))
            if os.path.exists(dst):
                os.remove(dst)
            os.rename(src, dst)
    print("prévia", slug, round(time.time() - t), "s")


def perto(slug, alvo_z, lente, arquivo, **aj):
    """Close-up de frente: mesma luz, câmera longe com lente longa apontada para alvo_z (m)."""
    previa(slug, ("frente",), arquivo, ALVO_Z=alvo_z, LENTE=lente, ESCALA=aj.pop("ESCALA", 55), **aj)


def acabar(so=None, **aj):
    g = {"__name__": "a", "ACAB_SO": so}
    g.update(aj)
    exec(open(P + r"\acabamentos.py", encoding="utf-8").read(), g)


def vitrine(slug, n_tampas=24, amostras=40, render=True):
    """Monta a cena Vitrine da casa (mármore, luz aprovada) e renderiza a tampa separada (vitrine_tampa.py)."""
    c = _casas()[slug]
    bpy.data.collections[c["colecao"]].hide_render = False
    for n in c["estudio"]:
        if n in bpy.data.objects:
            bpy.data.objects[n].hide_render = False
    g = dict(__name__="v", CASA=slug, PEDRA="emperador", P_BRILHO=1.0, L_TOPO=6, AMOSTRAS=amostras,
             LARG=1320, ALT=1100, ESCALA=100, RENDER=False)
    exec(open(P + r"\vitrine.py", encoding="utf-8").read(), g)
    g2 = dict(__name__="t", PREFIXO=c["prefixo"], SLUG=slug, PECAS_TAMPA=c["tampa"], N_TAMPAS=n_tampas, RENDER=render)
    exec(open(P + r"\vitrine_tampa.py", encoding="utf-8").read(), g2)
    print("vitrine", slug, time.strftime("%H:%M"))


def fila_casas(casas):
    """Renderiza várias casas em sequência, sozinho (um timer começa a próxima quando a anterior acaba)."""
    ns = bpy.app.driver_namespace
    ns["fila_casas"] = list(casas)

    def maestro():
        if ns.get("vit_fila"):
            return 15
        if bpy.app.timers.is_registered(ns.get("vit_proximo", lambda: None)):
            return 15
        if not ns["fila_casas"]:
            print("todas as casas prontas", time.strftime("%H:%M"))
            return None
        slug = ns["fila_casas"].pop(0)
        try:
            vitrine(slug)
        except Exception as e:
            print("erro em", slug, e)
        return 20
    ns["maestro"] = maestro
    bpy.app.timers.register(maestro, first_interval=1, persistent=True)


ns = bpy.app.driver_namespace
for nome in ("protegido", "previa", "perto", "acabar", "vitrine", "fila_casas"):
    ns[nome] = globals()[nome]
ns["_casas"] = _casas
print("ferramentas prontas")
