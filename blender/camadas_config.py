"""Camadas da foto oficial: dados de cada casa (usado por camadas_foto.py no Blender e preparar_camadas.py no Python).

  foto     arquivo em referencias/          S      metros por pixel da foto (o mesmo do script do frasco)
  cx, yf   centro e linha do fundo do frasco na foto
  grupos   peças que dividem a mesma camada (o que não estiver em grupo nenhum fica com o material 3D de antes)
  some     peças que a camada do corpo já mostra (rótulo, faixa, líquido): ficam escondidas no render
  recorte  peça mole (pingentes) feita com o contorno da própria foto, à frente do corpo
  vidro    quanto do mármore passa pelo pé de vidro (0 a 1)
  bico     multiplica a cor do bico (luz forte da casa)      topo_liso  material do platô de cima do corpo
  topo     o mesmo que ombro, para a face de cima da tampa      recuo  borda descartada (px), quando a foto é desfocada
  fundo_branco  recorta o fundo branco da foto    fora  áreas da foto (px) que não entram na camada
  elev     altura da câmera da foto, em graus (quando não é a de CAMERAS)      nitidez  reforço para foto pequena
  so_laterais  na tampa, a face de cima fica com o material que já tinha        sem_dourado  camada sem a placa dourada
  base     linha da foto onde começa o pé de vidro maciço: dali para baixo o mármore aparece através dele
  ombro    px: o topo do ombro (que a foto de frente não mostra) repete a faixa logo abaixo da quina
  corte    área usada da foto (x0, y0, x1, y1)     k   ampliação da área (fotos menores)
"""
FOTOS = {
    "creed": dict(foto="cr_1.jpg", S=9.81e-5, cx=997, yf=1800, corte=(640, 520, 1360, 1830), k=1,
                grupos=dict(tampa=['CR_Tampa'], corpo=['CR_Corpo']), base=1690, ombro=24, some=['CR_PrataInterna', 'CR_Faixa', 'CR_Placa', 'CR_Emblema']),
    "bdk": dict(foto="gc_nome.png", S=1.17e-4, cx=799, yf=1616, corte=(550, 460, 1050, 1640), k=2,
                grupos=dict(tampa=['GC_Tampa'], gola=['GC_Colarinho'], corpo=['GC_Corpo']), base=1516, vidro=0.6, some=['GC_Liquido', 'GC_Rotulo']),
    "pdm": dict(foto="pdm_duo.png", S=1.377e-4, cx=652.5, yf=1223.5, corte=(400, 280, 895, 1250), k=2,
                grupos=dict(tampa=['PDM_Tampa', 'PDM_Botao', 'PDM_BaseTampa'], gola=['PDM_CordaoGargalo'], corpo=['PDM_Corpo']), bico=0.5,
                some=['PDM_Conta', 'PDM_CordaoA', 'PDM_CordaoB', 'PDM_PingenteA_Cabeca', 'PDM_PingenteA_Anel', 'PDM_PingenteA_Franja',
                      'PDM_PingenteB_Cabeca', 'PDM_PingenteB_Anel', 'PDM_PingenteB_Franja'],
                # corda, conta e os dois pingentes: contorno seguido na foto (px) e distância à frente do eixo (altura m, y m)
                recorte=dict(nome="PDM_Pingentes", fundo=[(0.0, -0.0225), (0.080, -0.0225), (0.090, -0.0200), (0.0975, -0.0135), (0.13, -0.0125)],
                             pontos=[(731.0, 491.0), (745.0, 492.5), (751.5, 504.5), (768.5, 520.0), (775.5, 533.0), (778.5, 548.5), (791.0, 570.0), (800.0, 595.0), (813.0, 620.0), (820.5, 645.0), (820.5, 665.0), (835.0, 674.0), (846.0, 689.0), (847.0, 709.0), (840.5, 726.0), (832.0, 736.0), (833.0, 758.0), (845.0, 775.0), (856.0, 815.0), (864.0, 870.0), (870.5, 925.0), (870.5, 960.0), (840.0, 968.0), (800.0, 971.5), (767.5, 966.0), (764.5, 952.0), (750.0, 950.5), (725.0, 946.5), (700.0, 943.0), (695.5, 925.0), (700.0, 870.0), (707.5, 815.0), (716.0, 765.0), (727.5, 735.0), (742.0, 721.5), (742.0, 705.0), (735.5, 690.0), (733.5, 670.0), (737.5, 650.0), (749.0, 638.0), (760.5, 633.5), (761.5, 610.0), (757.5, 585.0), (752.0, 560.0), (744.5, 540.0), (735.0, 526.5), (722.5, 524.0), (715.5, 515.0), (716.0, 501.0)])),
    "nishane": dict(foto="ni_1.jpg", S=1.274e-4, cx=725, yf=1403, corte=(420, 480, 1030, 1430), k=2,
                grupos=dict(tampa=['NI_Tampa', 'NI_Aba'], corpo=['NI_Corpo']), some=[]),
    "mfk": dict(foto="mfk_br540_1.png", S=7.5e-5, cx=998, yf=1766, corte=(620, 560, 1380, 1790), k=1,
                grupos=dict(tampa=['MFK_Tampa'], gola=['MFK_Gola'], corpo=['MFK_Corpo']), base=1672, ombro=34, topo=60, some=['MFK_Liquido', 'MFK_Rotulo']),
    "byredo": dict(foto="by_1_full_no.jpg", S=5.68e-5, cx=1382, yf=2378, corte=(850, 890, 1920, 2430), k=1,
                grupos=dict(tampa=['BY_Tampa'], corpo=['BY_Corpo']), base=2306, recuo=dict(tampa=9), some=['BY_Liquido', 'BY_Colarinho', 'BY_Rotulo']),
    "crivelli": dict(foto="mc_2.png", S=1.53e-4, cx=527, yf=922.5, corte=(370, 220, 690, 950), k=2,
                grupos=dict(tampa=['MC_Tampa'], anel=['MC_Anel'], corpo=['MC_Corpo']), ombro=16, some=['MC_Liquido', 'MC_Valvula', 'MC_Tubo', 'MC_Rotulo']),
    "xerjoff": dict(foto="xj_1.png", S=1.005e-4, cx=795, yf=1482, corte=(470, 100, 1120, 1510), k=1,
                grupos=dict(tampa=['XJ_Tampa'], corpo=['XJ_Corpo']), bico=0.5, some=['XJ_Placa']),
    "sospiro": dict(foto="sos_1.png", S=1.596e-4, cx=528.5, yf=1036.5, corte=(290, 50, 770, 1040), k=2,
                grupos=dict(tampa=['SOS_Tampa', 'SOS_Cupula'], corpo=['SOS_Corpo']), some=['SOS_Medalhao']),
    # Initio: foto de frente (pequena, 520 px); só a placa do alto da tampa vem da foto grande em 3/4 (projetar_foto_initio.py)
    "initio": dict(foto="in_frente.webp", S=3.14e-4, cx=259, yf=434, corte=(150, 60, 370, 450), k=4,
                   grupos=dict(tampa=["IN_Tampa"], gola=["IN_Colarinho"], corpo=["IN_Corpo"]), some=[], elev=3.2, topo_liso="IN_PretoFosco", bico=0.5,
                   fundo_branco=True, fora=dict(corpo=[(212, 60, 308, 184), (332, 60, 370, 198), (150, 60, 176, 198)]), recuo=dict(corpo=5), nitidez=1.1, so_laterais=True, sem_dourado=["tampa"]),
}
