"""Heuristica geometrica: visibilidad + envolvente convexa + insercion.

Pasos para cada peso lambda en [0, 1]:
  1. Coste escalar de cada tramo del grafo navegable (visibilidad):
       s(i, j) = lambda * D[i][j] / d_media + (1 - lambda) * R[i][j] / r_media
  2. Ruta inicial: la envolvente convexa (Andrew) del hub y los destinos.
     En el plano, el orden de la envolvente es el de la ruta optima para
     esos puntos, asi que es un buen esqueleto.
  3. Insercion mas barata: se mete cada destino que falta en el hueco que
     menos coste anade, hasta completar la ruta. O(N^3) en total.
  4. Mejora 2-opt: si dos tramos se cruzan (o en general si invertir un
     trozo baja el coste) se invierte el trozo. Con coste euclideo, 2-opt
     deshace los cruces de la ruta consigo misma.
  5. Se colocan las recargas con la regla voraz del modelo.
Con varios lambda se obtienen varias rutas; se quedan las no dominadas.
"""
from comun.geometria import envolvente_convexa
from comun.pareto import no_dominadas


def _ruta_para_peso(prob, lam, contador):
    P = prob.P
    dn, rn = prob.d_media, prob.r_media
    s = [[lam * prob.D[i][j] / dn + (1 - lam) * prob.R[i][j] / rn for j in range(P)]
         for i in range(P)]

    # Paso 2: envolvente convexa de hub + destinos.
    nodos = [0] + prob.destinos
    env = [nodos[t] for t in envolvente_convexa([prob.pois[n] for n in nodos])]
    if 0 in env:
        t = env.index(0)
        ciclo = env[t:] + env[:t]
    else:
        # El hub queda dentro: se inserta en el mejor hueco de la envolvente.
        best = min(range(len(env)),
                   key=lambda t: s[env[t]][0] + s[0][env[(t + 1) % len(env)]]
                   - s[env[t]][env[(t + 1) % len(env)]])
        ciclo = [0] + env[best + 1:] + env[:best + 1]
    pendientes = [n for n in prob.destinos if n not in ciclo]

    # Paso 3: insercion mas barata.
    while pendientes:
        mejor = None
        for n in pendientes:
            for t in range(len(ciclo)):
                a, b = ciclo[t], ciclo[(t + 1) % len(ciclo)]
                contador[0] += 1
                extra = s[a][n] + s[n][b] - s[a][b]
                if mejor is None or extra < mejor[0]:
                    mejor = (extra, n, t + 1)
        _, n, pos = mejor
        ciclo.insert(pos, n)
        pendientes.remove(n)

    # Paso 4: 2-opt (primera mejora) sobre el ciclo cerrado en el hub.
    ruta = ciclo + [0]
    mejora = True
    while mejora:
        mejora = False
        for i in range(1, len(ruta) - 2):
            for j in range(i + 1, len(ruta) - 1):
                contador[0] += 1
                a, b = ruta[i - 1], ruta[i]
                c, d = ruta[j], ruta[j + 1]
                if s[a][c] + s[b][d] < s[a][b] + s[c][d] - 1e-12:
                    ruta[i:j + 1] = reversed(ruta[i:j + 1])
                    mejora = True
    return ruta[1:-1]


def resolver(prob, pesos=11):
    """Devuelve dict con el frente [(objetivos, ruta)] y las operaciones
    elementales contadas (evaluaciones de insercion y de 2-opt)."""
    contador = [0]
    sols = []
    for t in range(pesos):
        lam = t / (pesos - 1)
        orden = _ruta_para_peso(prob, lam, contador)
        res = prob.decodificar(orden)
        if res is not None:
            ruta, f = res
            sols.append((f, ruta))
    return {"frente": no_dominadas(sols), "operaciones": contador[0]}
