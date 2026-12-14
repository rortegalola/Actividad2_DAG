"""Dominancia de Pareto, archivo de no dominadas y metricas de calidad.

Todos los objetivos se minimizan: (distancia, riesgo, recargas).
"""
import math


TOL = 1e-9


def domina(a, b):
    """a domina a b si no es peor en nada y es mejor en algo. La tolerancia
    evita que una misma ruta recorrida al reves (misma distancia salvo
    redondeo) cuente como mejor."""
    return (all(x <= y + TOL for x, y in zip(a, b)) and
            any(x < y - TOL for x, y in zip(a, b)))


def no_dominadas(sols):
    """Filtra una lista de (objetivos, ruta) y deja el frente de Pareto.
    Si dos soluciones tienen el mismo vector, se queda una."""
    frente = []
    vistos = set()
    for f, ruta in sorted(sols, key=lambda s: s[0]):
        clave = tuple(round(x, 9) for x in f)
        if clave in vistos:
            continue
        if any(domina(g, f) for g, _ in frente):
            continue
        frente = [(g, r) for g, r in frente if not domina(f, g)]
        frente.append((f, ruta))
        vistos.add(clave)
    return frente


class Archivo:
    """Conjunto de soluciones no dominadas que se va actualizando."""

    def __init__(self, maximo=None):
        self.sols = []          # lista de (objetivos, ruta)
        self.maximo = maximo

    def debil_dominado(self, f):
        """True si algun punto del archivo es igual o mejor que f en todo."""
        return any(all(x <= y + TOL for x, y in zip(g, f)) for g, _ in self.sols)

    def anadir(self, f, ruta):
        if self.debil_dominado(f):
            return False
        self.sols = [(g, r) for g, r in self.sols if not domina(f, g)]
        self.sols.append((tuple(f), list(ruta)))
        if self.maximo and len(self.sols) > self.maximo:
            self._recortar()
        return True

    def _recortar(self):
        """Quita la solucion con menor distancia de crowding (NSGA-II)."""
        cd = crowding([f for f, _ in self.sols])
        peor = min(range(len(self.sols)), key=lambda i: cd[i])
        del self.sols[peor]


def crowding(frente):
    """Distancia de crowding de NSGA-II: los extremos valen infinito y el
    resto suma, por objetivo, el hueco normalizado entre sus vecinos."""
    n = len(frente)
    cd = [0.0] * n
    if n <= 2:
        return [math.inf] * n
    for m in range(len(frente[0])):
        orden = sorted(range(n), key=lambda i: frente[i][m])
        lo, hi = frente[orden[0]][m], frente[orden[-1]][m]
        cd[orden[0]] = cd[orden[-1]] = math.inf
        if hi - lo < 1e-12:
            continue
        for t in range(1, n - 1):
            cd[orden[t]] += (frente[orden[t + 1]][m] - frente[orden[t - 1]][m]) / (hi - lo)
    return cd


def normalizar(frente, ideal, nadir):
    out = []
    for f in frente:
        out.append(tuple((x - lo) / (hi - lo) if hi - lo > 1e-12 else 0.0
                         for x, lo, hi in zip(f, ideal, nadir)))
    return out


def hipervolumen_2d(puntos, ref):
    """Area dominada por puntos 2D (minimizacion) hasta ref."""
    pts = sorted(p for p in puntos if p[0] < ref[0] and p[1] < ref[1])
    area, y_min = 0.0, ref[1]
    for x, y in pts:
        if y < y_min:
            area += (ref[0] - x) * (y_min - y)
            y_min = y
    return area


def hipervolumen_3d(puntos, ref):
    """Volumen dominado en 3D, exacto, por cortes en el tercer objetivo.

    Para cada valor z ordenado, el corte a esa altura es el area 2D que
    dominan los puntos con tercer objetivo <= z, y se mantiene hasta el
    siguiente valor de z (o hasta ref[2])."""
    pts = [p for p in puntos if all(x < r for x, r in zip(p, ref))]
    if not pts:
        return 0.0
    zs = sorted(set(p[2] for p in pts))
    vol = 0.0
    for t, z in enumerate(zs):
        z_sig = zs[t + 1] if t + 1 < len(zs) else ref[2]
        area = hipervolumen_2d([(p[0], p[1]) for p in pts if p[2] <= z], ref[:2])
        vol += area * (z_sig - z)
    return vol


def diversidad(frente_norm):
    """Distancia euclidea media entre todos los pares de soluciones del
    frente, en el espacio normalizado de objetivos."""
    n = len(frente_norm)
    if n < 2:
        return 0.0
    tot = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            tot += math.dist(frente_norm[i], frente_norm[j])
    return tot / (n * (n - 1) / 2)
