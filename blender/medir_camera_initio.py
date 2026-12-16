"""Ajusta uma câmera (perspectiva real) aos cantos do corpo da Initio na foto oficial in_1.png (2160 x 2160).

Pontos medidos no contorno (recorte alfa):
  N_b canto de baixo da frente (cruzamento das duas bordas do fundo), R_b canto de baixo direito,
  L_b canto de baixo esquerdo, R_t / L_t topo das bordas verticais (onde começam os chanfros do ombro).
Mundo: N_b na origem, frente ao longo de +X (largura W=1), lateral ao longo de +Y (profundidade D), Z para cima.
Saída: D/W, Hs/W (altura das faces laterais) e os ângulos da câmera.
"""
import numpy as np

pts2d = {"N_b": (973, 1968), "R_b": (1576, 1612), "L_b": (581, 1607), "R_t": (1600, 815), "L_t": (558, 830)}


HS_FIXO = 1.24   # altura das faces laterais medida na foto de frente (in_frente.webp)


def projetar(p, par):
    D, yaw, pitch, dist, f, cx, cy = par
    Hs = HS_FIXO
    alvo = np.array([0.5, D / 2, Hs / 2])
    # câmera na frente-esquerda, acima, olhando para o alvo
    dirc = np.array([-np.sin(yaw) * np.cos(pitch), -np.cos(yaw) * np.cos(pitch), np.sin(pitch)])
    cam = alvo + dirc * dist
    fwd = (alvo - cam) / np.linalg.norm(alvo - cam)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    v = np.array(p) - cam
    x, y, z = v @ right, v @ up, v @ fwd
    return np.array([cx + f * x / z, cy - f * y / z])


def mundo(par):
    D, Hs = par[0], HS_FIXO
    return {"N_b": (0, 0, 0), "R_b": (1, 0, 0), "L_b": (0, D, 0), "R_t": (1, 0, Hs), "L_t": (0, D, Hs)}


def erro(par):
    if par[0] <= 0.2 or par[3] <= 1.5 or par[4] <= 100:
        return 1e12
    w = mundo(par)
    return sum(np.sum((projetar(w[k], par) - np.array(v)) ** 2) for k, v in pts2d.items())


def nelder_mead(f, x0, passos, it=2500):
    n = len(x0)
    simp = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * passos[i] for i in range(n)]
    vals = [f(s) for s in simp]
    for _ in range(it):
        o = np.argsort(vals); simp = [simp[i] for i in o]; vals = [vals[i] for i in o]
        c = np.mean(simp[:-1], axis=0)
        r = c + (c - simp[-1]); fr = f(r)
        if fr < vals[0]:
            e = c + 2 * (c - simp[-1]); fe = f(e)
            simp[-1], vals[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < vals[-2]:
            simp[-1], vals[-1] = r, fr
        else:
            k = c + 0.5 * (simp[-1] - c); fk = f(k)
            if fk < vals[-1]:
                simp[-1], vals[-1] = k, fk
            else:
                simp = [simp[0] + 0.5 * (s - simp[0]) for s in simp]; vals = [f(s) for s in simp]
    i = int(np.argmin(vals)); return simp[i], vals[i]


melhor = None
for D0 in (0.7, 0.95):
    for p0 in (0.5, 0.8):
        x, e = nelder_mead(erro, [D0, 0.6, p0, 6.0, 3000, 1080, 1250], [0.1, 0.2, 0.1, 2, 800, 100, 100])
        if melhor is None or e < melhor[1]:
            melhor = (x, e)
x, e = melhor
D, yaw, pitch, dist, f, cx, cy = x
print(f"erro médio {np.sqrt(e / len(pts2d)):.1f} px | D/W = {D:.3f} | Hs/W fixo = {HS_FIXO} | giro {np.degrees(yaw):.1f}° | "
      f"elevação {np.degrees(pitch):.1f}° | distância {dist:.2f} W | foco {f:.0f} px | centro ({cx:.0f}, {cy:.0f})")
for k, v in pts2d.items():
    print(k, v, "->", np.round(projetar(mundo(x)[k], x), 1))
