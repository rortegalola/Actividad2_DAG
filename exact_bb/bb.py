"""Ramificacion y poda multiobjetivo (backtracking con cotas).

Recorre en profundidad el arbol de rutas parciales. Cada nodo del arbol es
(punto actual, destinos visitados, distancia, riesgo, recargas, bateria).
Desde un nodo se puede volar a cualquier destino pendiente de dos formas:
directo, o pasando antes por un cargador (estacion o hub) donde se llena
la bateria. Al final se vuelve al hub, tambien directo o recargando antes.

Podas (todas conservan el frente de Pareto exacto):
  1. Bateria: no se baja de cero y se llega a cada punto con la reserva
     minima para alcanzar despues un cargador.
  2. Cota inferior: distancia y riesgo acumulados + el tramo de entrada mas
     barato de cada destino pendiente y del hub; recargas acumuladas + las
     que hacen falta como minimo para cubrir la energia pendiente. Si algun
     punto del archivo es igual o mejor que esa cota en los tres
     objetivos, la rama no puede aportar nada nuevo.
  3. Dominancia de etiquetas: si ya se llego al mismo punto con los
     mismos destinos visitados gastando menos o igual en todo y con mas o
     igual bateria, la rama actual sobra.
El archivo puede arrancar con las soluciones de la heuristica geometrica,
que dan cotas superiores desde el principio.

Se cuentan las ramas cortadas por cada poda. La busqueda se detiene al
llegar al limite de tiempo o, si se indica, al limite de nodos visitados
(este ultimo no depende de la maquina, asi que da siempre el mismo
resultado).

Coste: el arbol completo tiene del orden de N! * (H+1)^N hojas, con H
cargadores, asi que el peor caso es exponencial. Por eso hay un limite de
tiempo; si salta, se devuelve el mejor frente encontrado y completo=False.
"""
import math
import time

from comun.pareto import Archivo


def resolver(prob, limite_s=60.0, semilla_archivo=None, podas=True,
             con_bateria=True, limite_nodos=None):
    """Devuelve dict con el frente [(objetivos, ruta)], nodos visitados,
    podas de cada tipo, si la busqueda termino (completo) y, si no, que
    limite salto ("tiempo" o "nodos")."""
    N, B = prob.N, prob.B
    D, R, C = prob.D, prob.R, prob.C
    reserva = prob.reserva if (podas and con_bateria) else [0.0] * prob.P
    cargadores = prob.cargadores
    todos = (1 << N) - 1

    # Tramo de entrada mas barato a cada punto (para las cotas).
    def min_entrada(M, j):
        return min(M[i][j] for i in range(prob.P) if i != j)
    in_d = [min_entrada(D, j) for j in range(prob.P)]
    in_r = [min_entrada(R, j) for j in range(prob.P)]
    in_c = [min_entrada(C, j) for j in range(prob.P)]

    archivo = Archivo()
    if semilla_archivo:
        for f, ruta in semilla_archivo:
            archivo.anadir(f, ruta)

    etiquetas = {}
    nodos = 0
    revision = [0]
    t0 = time.process_time()
    cortado = False
    motivo = None
    contador_podas = {"bateria": 0, "cota": 0, "etiqueta": 0}
    escala_r = prob.d_media / prob.r_media

    def dominada_por_etiqueta(clave, d, r, k, b):
        lista = etiquetas.get(clave)
        if lista is None:
            etiquetas[clave] = [(d, r, k, b)]
            return False
        for (d2, r2, k2, b2) in lista:
            if d2 <= d + 1e-12 and r2 <= r + 1e-12 and k2 <= k and b2 >= b - 1e-12:
                return True
        lista[:] = [e for e in lista if not (d <= e[0] and r <= e[1] and k <= e[2] and b >= e[3])]
        lista.append((d, r, k, b))
        return False

    def visitar(cur, mask, d, r, k, b, ruta):
        nonlocal nodos, cortado, motivo
        if cortado:
            return
        nodos += 1
        if limite_nodos is not None and nodos >= limite_nodos:
            cortado, motivo = True, "nodos"
            return
        if nodos >= revision[0]:
            revision[0] = nodos + 1000
            if time.process_time() - t0 > limite_s:
                cortado, motivo = True, "tiempo"
                return
        if mask == todos:
            # Solo falta volver al hub.
            opciones = []
            if b - C[cur][0] >= -1e-9 or not con_bateria:
                opciones.append((d + D[cur][0], r + R[cur][0], k, [0]))
            else:
                contador_podas["bateria"] += 1
            for h in cargadores:
                if h == 0 or h == cur:
                    continue
                if not con_bateria or (C[cur][h] <= b + 1e-9 and B - C[h][0] >= -1e-9):
                    opciones.append((d + D[cur][h] + D[h][0], r + R[cur][h] + R[h][0],
                                     k + 1, [h, 0]))
                else:
                    contador_podas["bateria"] += 1
            for d2, r2, k2, extra in opciones:
                nodos += 1
                archivo.anadir((d2, r2, k2), ruta + extra)
            return

        if podas:
            pend = [j for j in range(1, N + 1) if not mask >> (j - 1) & 1]
            lb_d = d + sum(in_d[j] for j in pend) + in_d[0]
            lb_r = r + sum(in_r[j] for j in pend) + in_r[0]
            falta = sum(in_c[j] for j in pend) + in_c[0] - b
            lb_k = k + (math.ceil(falta / B - 1e-9) if falta > 0 else 0)
            if archivo.debil_dominado((lb_d, lb_r, lb_k)):
                contador_podas["cota"] += 1
                return
            if dominada_por_etiqueta((cur, mask), d, r, k, b):
                contador_podas["etiqueta"] += 1
                return

        hijos = []
        for j in range(1, N + 1):
            if mask >> (j - 1) & 1:
                continue
            nm = mask | (1 << (j - 1))
            # Directo.
            if not con_bateria or b - C[cur][j] >= reserva[j] - 1e-9:
                hijos.append((d + D[cur][j], r + R[cur][j], k,
                              b - C[cur][j], j, nm, [j]))
            else:
                contador_podas["bateria"] += 1
            # Recargando antes en un cargador h.
            for h in cargadores:
                if h == cur:
                    continue
                if not con_bateria or (C[cur][h] <= b + 1e-9 and
                                       B - C[h][j] >= reserva[j] - 1e-9):
                    hijos.append((d + D[cur][h] + D[h][j], r + R[cur][h] + R[h][j],
                                  k + 1, B - C[h][j], j, nm, [h, j]))
                else:
                    contador_podas["bateria"] += 1
        # Primero las ramas mas prometedoras (distancia y riesgo escalados).
        hijos.sort(key=lambda h: h[0] + escala_r * h[1] + 5 * h[2])
        for d2, r2, k2, b2, j, nm, extra in hijos:
            visitar(j, nm, d2, r2, k2, b2, ruta + extra)

    visitar(0, 0, 0.0, 0.0, 0, B, [0])
    frente = sorted(archivo.sols, key=lambda s: s[0])
    return {"frente": frente, "nodos": nodos, "completo": not cortado,
            "motivo_corte": motivo, "podas": contador_podas,
            "etiquetas": sum(len(v) for v in etiquetas.values())}
