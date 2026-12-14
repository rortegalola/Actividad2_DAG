"""Recocido simulado multiobjetivo con archivo de Pareto.

Se lanzan varias cadenas de recocido, cada una con un peso lambda distinto
para escalar distancia y riesgo (las recargas suman con un peso fijo):
    coste = lambda * d / d_media + (1 - lambda) * r / r_media + 0.5 * k
Cada cadena parte de un orden aleatorio de los destinos. En cada paso se
propone un vecino con uno de tres movimientos (invertir un trozo 2-opt,
intercambiar dos destinos o mover uno de sitio), se decodifica con la
regla de recargas y se acepta con el criterio de Metropolis:
    si empeora en delta, se acepta con probabilidad exp(-delta / T)
La temperatura baja de forma geometrica desde T0 hasta Tf.
Toda solucion evaluada se ofrece al archivo de no dominadas. Si el archivo
pasa de su tamano maximo, se quita la de menor distancia de crowding
(la misma idea que usa NSGA-II para conservar la diversidad).

Coste: evaluaciones fijas (presupuesto) por O(N) cada decodificacion, asi
que crece de forma lineal con N para un presupuesto dado. Si el
presupuesto se hace proporcional a N, crece como O(N^2).
"""
import math
import random

from comun.pareto import Archivo


def _vecino(orden, rng):
    o = orden[:]
    n = len(o)
    i, j = sorted(rng.sample(range(n), 2))
    mov = rng.random()
    if mov < 0.5:
        o[i:j + 1] = reversed(o[i:j + 1])          # 2-opt
    elif mov < 0.75:
        o[i], o[j] = o[j], o[i]                    # intercambio
    else:
        x = o.pop(i)                               # mover un destino
        o.insert(j, x)
    return o


def resolver(prob, semilla=1, evaluaciones=None, cadenas=6, t0=0.5, tf=0.002,
             tam_archivo=60, historial=False, ventana=500):
    """Si historial=True, devuelve tambien, para cada cadena, la evolucion
    del mejor coste escalar, del coste actual, de la temperatura y de la
    tasa de aceptacion de vecinos peores (en ventanas de 'ventana' pasos).
    El historial no consume numeros aleatorios: el frente es el mismo."""
    rng = random.Random(semilla)
    if evaluaciones is None:
        evaluaciones = 4000 * prob.N
    por_cadena = evaluaciones // cadenas
    alfa = (tf / t0) ** (1.0 / por_cadena)
    archivo = Archivo(maximo=tam_archivo)
    dn, rn = prob.d_media, prob.r_media
    n_eval = 0
    hist = []

    for c in range(cadenas):
        lam = c / (cadenas - 1) if cadenas > 1 else 0.5

        def coste(f):
            return lam * f[0] / dn + (1 - lam) * f[1] / rn + 0.5 * f[2]

        # Solucion inicial aleatoria y factible.
        while True:
            orden = prob.destinos[:]
            rng.shuffle(orden)
            res = prob.decodificar(orden)
            n_eval += 1
            if res is not None:
                break
        ruta, f = res
        archivo.anadir(f, ruta)
        actual = coste(f)
        mejor = actual
        T = t0
        h = {"lambda": lam, "paso": [], "mejor": [], "actual": [], "temperatura": [],
             "aceptacion_peores": []}
        peores = aceptadas_peores = 0
        for paso in range(1, por_cadena + 1):
            cand = _vecino(orden, rng)
            res = prob.decodificar(cand)
            n_eval += 1
            T *= alfa
            if res is not None:
                ruta, f = res
                archivo.anadir(f, ruta)
                nuevo = coste(f)
                delta = nuevo - actual
                if delta > 0:
                    peores += 1
                if delta <= 0 or rng.random() < math.exp(-delta / T):
                    if delta > 0:
                        aceptadas_peores += 1
                    orden, actual = cand, nuevo
                    mejor = min(mejor, actual)
            if historial and paso % ventana == 0:
                h["paso"].append(paso)
                h["mejor"].append(mejor)
                h["actual"].append(actual)
                h["temperatura"].append(T)
                h["aceptacion_peores"].append(aceptadas_peores / peores if peores else 0.0)
                peores = aceptadas_peores = 0
        if historial:
            hist.append(h)
    frente = sorted(archivo.sols, key=lambda s: s[0])
    res = {"frente": frente, "evaluaciones": n_eval}
    if historial:
        res["historial"] = hist
    return res
