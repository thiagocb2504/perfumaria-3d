"""Parâmetros de cada casa para a cena "Vitrine" (vitrine.py + vitrine_sequencia.py).

A luz, o fundo e o estúdio de reflexos de cada frasco são OS MESMOS das prévias aprovadas (previa.py),
para o frasco no site sair igual ao que foi aprovado. Tirado das últimas chamadas aprovadas de cada frasco.
  colecao   coleção do Blender          prefixo  prefixo dos objetos (<prefixo>_Tampa, _Bico, _Corpo)
  tampa     peças que saem junto com a tampa (as mesmas do TAMPAS em bicos_atomizadores.py)
  estudio   objetos de estúdio (ciclorama/piso) que só aparecem em reflexos e refrações
  script    ajustes passados ao script do frasco na prévia aprovada
  luz       ajustes do previa.py (L_CHAVE, L_PREENCH, L_AMB, L_CONTRA, L_TAM, FUNDO, LADOS_ESCUROS,
            LUZ_REFLEXO, LUZ_TRANSMISSAO, PISO_BRANCO, L_PISO, REBOTES)
"""

CASAS = {
    "mfk": dict(tampa=['MFK_Tampa'], colecao="MFK_BaccaratRouge540", prefixo="MFK", estudio=["PrevX_Ciclorama_MFK"],
                luz=dict(L_CHAVE=45, L_PREENCH=20, L_AMB=1.6, L_CONTRA=8, L_TAM=1.2, FUNDO=(1.0, 1.0, 1.0),
                         LADOS_ESCUROS=0.0, LUZ_REFLEXO=False, LUZ_TRANSMISSAO=False, REBOTES=32)),
    "crivelli": dict(tampa=['MC_Tampa'], colecao="Crivelli_OudMaracuja", prefixo="MC",
                     estudio=["PrevX_Ciclorama_Crivelli", "PrevX_PisoEscuro_Crivelli"],
                     luz=dict(L_CHAVE=45, L_PREENCH=12, L_AMB=1.7, L_CONTRA=8, L_TAM=1.2, FUNDO=(1.0, 1.0, 1.0),
                              LADOS_ESCUROS=0.35, LUZ_REFLEXO=False, LUZ_TRANSMISSAO=True, L_PISO=0.9, REBOTES=32)),
    "byredo": dict(tampa=['BY_Tampa'], colecao="Byredo_RoseNoMansLand", prefixo="BY", estudio=[],
                   luz=dict(L_CHAVE=45, L_PREENCH=34, L_AMB=0.3, L_CONTRA=5, L_TAM=1.2, FUNDO=(0.93, 0.88, 0.82),
                            LADOS_ESCUROS=0.0, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=True, PISO_BRANCO=True, L_PISO=1.5, REBOTES=32)),
    "bdk": dict(tampa=['GC_Tampa'], colecao="BDK_GrisCharnel", prefixo="GC", estudio=[],
                luz=dict(L_CHAVE=45, L_PREENCH=34, L_AMB=0.3, L_CONTRA=5, L_TAM=1.2, FUNDO=(0.93, 0.88, 0.82),
                         LADOS_ESCUROS=0.0, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=True, PISO_BRANCO=True, L_PISO=1.5, REBOTES=32)),
    "amouage": dict(tampa=['J40_Tampa', 'J40_Safira', 'J40_SafiraAro'], colecao="Amouage_Jubilation40", prefixo="J40", estudio=["PrevX_Reflexos_Amouage"],   # estudio_amouage.py
                    luz=dict(L_CHAVE=34, L_PREENCH=16, L_AMB=0.75, L_CONTRA=5, L_TAM=1.2, FUNDO=(0.93, 0.88, 0.82),
                             LADOS_ESCUROS=0.0, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=False, REBOTES=16)),
    "creed": dict(tampa=['CR_Tampa'], colecao="Creed_AventusCologne", prefixo="CR", estudio=["PrevX_Reflexos_Creed"],   # estudio_reflexos.py: E_BASE .95, E_FORTE 4, E_FRACA 2.5, E_TETO 2, E_CHAO .25
                  script=dict(COR_PRATA=(0.75, 0.75, 0.77), RUGOSIDADE_PRATA=0.12),
                  luz=dict(L_CHAVE=45, L_PREENCH=34, L_AMB=1.8, L_CONTRA=5, L_TAM=1.2, FUNDO=(0.79, 0.78, 0.75),
                           LADOS_ESCUROS=0.3, LUZ_REFLEXO=False, LUZ_TRANSMISSAO=True, PISO_BRANCO=True, L_PISO=1.25, REBOTES=16)),
    "initio": dict(tampa=['IN_Tampa'], colecao="Initio_OudForGreatness", prefixo="IN", estudio=[],
                   luz=dict(L_CHAVE=45, L_PREENCH=34, L_AMB=1.2, L_CONTRA=8, L_TAM=1.2, FUNDO=(0.95, 0.95, 0.95),
                            LADOS_ESCUROS=0.0, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=True, REBOTES=16)),
    "nishane": dict(tampa=['NI_Tampa', 'NI_Aba', 'NI_Disco'], script=dict(NI_OURO=(1.0, 0.69, 0.25)), colecao="Nishane_Hacivat", prefixo="NI", estudio=["PrevX_Ciclorama_Nishane", "PrevX_PisoEscuro_Nishane"],
                    luz=dict(L_CHAVE=20, L_PREENCH=8, L_AMB=1.0, L_CONTRA=4, L_TAM=1.2, FUNDO=(1.0, 1.0, 1.0),
                             LADOS_ESCUROS=0.0, LUZ_REFLEXO=False, LUZ_TRANSMISSAO=True, REBOTES=16)),
    "pdm": dict(tampa=['PDM_Tampa', 'PDM_Botao', 'PDM_BaseTampa'], colecao="PdM_Delina", prefixo="PDM", estudio=["PrevX_Ciclorama_PdM", "PrevX_PisoEscuro_PdM"],
                luz=dict(L_CHAVE=0, L_PREENCH=0, L_AMB=4.9, L_CONTRA=4, L_TAM=1.2, FUNDO=(1.0, 1.0, 1.0),
                         LADOS_ESCUROS=1.0, LUZ_REFLEXO=False, LUZ_TRANSMISSAO=True, REBOTES=16)),
    "sospiro": dict(tampa=['SOS_Tampa', 'SOS_Cupula'], colecao="Sospiro_Vibrato", prefixo="SOS", estudio=[],
                    luz=dict(L_CHAVE=2.0, L_PREENCH=1.0, L_AMB=2.0, L_CONTRA=2, L_TAM=1.2, FUNDO=(0.94, 0.94, 0.94),
                             LADOS_ESCUROS=0.5, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=True, REBOTES=12)),
    "xerjoff": dict(tampa=['XJ_Tampa'], colecao="Xerjoff_ErbaPura", prefixo="XJ", estudio=[],
                    luz=dict(L_CHAVE=2.0, L_PREENCH=1.0, L_AMB=2.0, L_CONTRA=2, L_TAM=1.2, FUNDO=(1.0, 1.0, 1.0),
                             LADOS_ESCUROS=0.0, LUZ_REFLEXO=True, LUZ_TRANSMISSAO=True, REBOTES=12)),
}
