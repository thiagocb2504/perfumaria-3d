"""Medidas do Amouage Jubilation 40 em px da foto oficial (jubilation40_full.jpg), usadas pelo modelo
(amouage_jubilation40.py) e pelo preparo das camadas (preparar_amouage.py)."""
import math


def interp(tab, x):
    """Interpolação cúbica monótona (Fritsch-Carlson): passa pelos pontos medidos sem ondular."""
    xs = [p[0] for p in tab]; ys = [p[1] for p in tab]
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    m_ = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
    h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
    return ((2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h * m_[i]
            + (3 * t * t - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t * t) * h * m_[i + 1])


def canto(a, q, b, n=10):
    """Quina arredondada (Bézier) de a até b com controle em q."""
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * q[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * q[1] + t * t * b[1])
            for t in [i / n for i in range(n + 1)]]


HW, CXV = 265.0, 1004.0                             # meia-largura e centro do vidro
OMBRO = [(0, 644), (60, 645.5), (110, 649), (150, 654), (190, 658), (225, 661.5), (HW, 666)]   # arco do ombro


def silhueta_px(d=0.0):
    """Contorno do vidro recuado d px para dentro (calculado, sem dobrar nos cantos do chanfro)."""
    R, CH, h, b = 20 - d, 19 - 0.586 * d, HW - d, 1411 - d
    om = lambda x: interp(OMBRO, x) + d
    topo = [(x, om(x)) for x in [(h - R) * i / 35 for i in range(36)]]
    dir_ = topo + canto(topo[-1], (h, om(h)), (h, om(h) + R))[1:]
    dir_ += [(h, 700 + 30 * i) for i in range(22)] + [(h, b - CH - 6)]
    dir_ += canto((h, b - CH - 3), (h, b - CH), (h - 2.1, b - CH + 2.1), 5)
    dir_ += canto((h - CH + 2.1, b - 2.1), (h - CH, b), (h - CH - 3, b), 5)
    dir_ += [(h - CH - 6, b)] + [(x, b) for x in range(225, -1, -15)]
    esq = [(-x, y) for x, y in reversed(dir_[1:-1])]
    return dir_ + esq


def contorno_vidro_px():
    return [(CXV + x, y) for x, y in silhueta_px()]


# bloco dourado: cada lado medido na foto (o frasco real não é perfeitamente simétrico); x absoluto da foto
OURO_ESQ = [(716, 772.5), (760, 776.5), (820, 778), (1000, 778), (1050, 779), (1130, 782), (1230, 786), (1290, 790), (1326, 794.5)]
OURO_DIR = [(712, 1244.5), (730, 1240), (800, 1234), (900, 1231), (1030, 1231), (1100, 1228), (1190, 1225), (1270, 1220), (1322, 1212.5)]
OURO_TOPO = [(786, 698.5), (800, 698), (840, 693.5), (880, 686), (920, 678.5), (960, 674), (1000, 672), (1080, 674), (1124, 678), (1160, 683.5), (1200, 688), (1232, 690)]
OURO_FUNDO = [(816, 1347.5), (840, 1346), (880, 1337), (920, 1330), (960, 1326.5), (1000, 1325.5), (1040, 1327), (1080, 1330.5), (1120, 1335.5), (1160, 1340.5), (1192, 1343)]


def ouro_px():
    """Contorno em px relativos ao centro do vidro, horário na foto a partir do alto."""
    def passo(tab, a, b, n):
        return [(a + (b - a) * k / n, interp(tab, a + (b - a) * k / n)) for k in range(n + 1)]
    topo = passo(OURO_TOPO, 786, 1232, 60)
    dir_ = [(x, y) for y, x in passo(OURO_DIR, 712, 1322, 60)]
    fundo = passo(OURO_FUNDO, 1192, 816, 50)
    esq = [(x, y) for y, x in passo(OURO_ESQ, 1326, 716, 60)]
    p = topo + canto(topo[-1], (1246, 691), dir_[0], 8)[1:-1] + dir_ + canto(dir_[-1], (1209, 1343), fundo[0], 10)[1:-1]
    p += fundo + canto(fundo[-1], (797.5, 1349), esq[0], 10)[1:-1] + esq + canto(esq[-1], (771, 699), topo[0], 8)[1:-1]
    return [(x - CXV, y) for x, y in p]


def contorno_ouro_px():
    return [(CXV + x, y) for x, y in ouro_px()]


SILH = [(622, 102), (620.8, 103.7), (608.5, 103.7), (607, 102.3), (605.5, 102.3), (604, 103.7), (601.2, 103.7), (600, 102.3), (598.8, 102.3), (597.4, 103.2),
        (577, 103.3), (550, 103.5), (541, 104.3), (529, 105.8), (520, 108.5), (514, 112.5), (508, 119.5), (502, 129), (496, 141),
        (490, 155), (486, 167), (483.2, 176.5), (481.5, 179.2), (478, 181), (466, 184.8), (448, 190.6), (430, 196.3), (423, 198.2), (421.2, 197.3)]
ARCO = [(421.2, 197.3), (420, 194.5), (409, 172.5), (400, 150), (391, 123.5), (385, 101), (380.5, 77), (377, 48), (375.4, 25), (375, 4)]


def contorno_tampa_px():
    d = [(x, y) for y, x in SILH] + [(x, y) for y, x in ARCO]
    d += [(48.5, 377), (48.5, 371), (47, 369.6), (0, 369.4)]
    return [(1005 + x, y) for x, y in d] + [(1005 - x, y) for x, y in reversed(d)]


# cordão (linha do centro) e ponteiras, seguidos na foto ampliada
CORDAO_ESQ = [(908, 642.5), (920.5, 644.8), (934, 649), (948.5, 654.8), (962.5, 662), (973, 672), (981.7, 682.8), (988, 691), (993, 712)]
CORDAO_DIR = [(1099, 643), (1078, 643.3), (1057, 645.5), (1039.5, 651), (1025.5, 661.8), (1015, 674), (1004.5, 689.8), (1000, 712)]
PONTEIRAS = [((989.2, 815.8), (988.4, 855.6)), ((1009.7, 799.4), (1015, 840.3))]
FIOS = [[(991.5, 778), (990.5, 800), (989.5, 818)], [(1005, 778), (1007, 790), (1009, 803)]]
MEDALHA = (997.5, 739.3, 49.7)
