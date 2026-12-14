"""Modelo del problema: grafo navegable, pesos vectoriales y evaluacion.

Indices de los puntos de interes (POI):
    0            hub central (tambien recarga)
    1..N         destinos
    N+1..N+S     estaciones de recarga

Grafo navegable (NetworkX): POI + vertices de las zonas no-fly empujados
hacia fuera. Hay arista entre dos nodos si el segmento que los une no toca
ninguna zona (test de interseccion de segmentos). Entre cada par de POI se
toma el camino mas corto en ese grafo (Dijkstra): si se ven, es el segmento
directo; si no, rodea las zonas. Cada tramo i->j lleva el vector
    w(i, j) = <distancia, riesgo, consumo de bateria>
    riesgo de un segmento = 1 / (1 + d_min a la zona no-fly mas cercana)
    consumo = k * (longitud - alfa * (viento . desplazamiento))
El consumo depende del sentido por el viento, asi que el grafo es dirigido.
"""
import math

import networkx as nx

from .geometria import (distancia, dist_segmento_poligono, segmento_cruza_poligono,
                        vertices_desplazados, punto_en_poligono)


class Problema:
    def __init__(self, inst):
        self.inst = inst
        self.zonas = inst["zonas_no_fly"]
        self.N = len(inst["destinos"])
        self.S = len(inst["estaciones"])
        self.pois = [tuple(inst["hub"])] + list(inst["destinos"]) + list(inst["estaciones"])
        self.P = len(self.pois)
        self.destinos = list(range(1, self.N + 1))
        self.estaciones = list(range(self.N + 1, self.P))
        self.cargadores = [0] + self.estaciones
        dron = inst["dron"]
        self.B = float(dron["bateria"])
        self.k = float(dron["consumo_por_km"])
        vx, vy = dron["viento"]
        lv = math.hypot(vx, vy) or 1.0
        self.viento = (vx / lv, vy / lv)
        self.alfa = float(dron["alfa_viento"])
        self._construir_grafo(inst.get("margen_rodeo_km", 0.3))
        self._construir_tramos()

    # ------------------------------------------------------------------
    def corta_zona(self, p, q):
        return any(segmento_cruza_poligono(p, q, z) for z in self.zonas)

    def riesgo_segmento(self, p, q):
        dmin = min(dist_segmento_poligono(p, q, z) for z in self.zonas)
        return 1.0 / (1.0 + dmin)

    def _construir_grafo(self, margen):
        G = nx.Graph()
        pos = {}
        for i, p in enumerate(self.pois):
            G.add_node(i, tipo="poi")
            pos[i] = p
        for zi, z in enumerate(self.zonas):
            for vi, w in enumerate(vertices_desplazados(z, margen)):
                # Se descarta el punto de paso si cae dentro de otra zona.
                if any(punto_en_poligono(w, z2) for z2 in self.zonas):
                    continue
                nombre = "w%d_%d" % (zi, vi)
                G.add_node(nombre, tipo="paso")
                pos[nombre] = w
        nodos = list(G.nodes)
        self.aristas_bloqueadas = []
        for a in range(len(nodos)):
            for b in range(a + 1, len(nodos)):
                u, v = nodos[a], nodos[b]
                if self.corta_zona(pos[u], pos[v]):
                    if isinstance(u, int) and isinstance(v, int):
                        self.aristas_bloqueadas.append((u, v))
                    continue
                G.add_edge(u, v, dist=distancia(pos[u], pos[v]))
        self.G = G
        self.pos = pos

    def _construir_tramos(self):
        P = self.P
        self.D = [[0.0] * P for _ in range(P)]
        self.R = [[0.0] * P for _ in range(P)]
        self.C = [[0.0] * P for _ in range(P)]
        self.camino = {}
        for i in range(P):
            _, caminos = nx.single_source_dijkstra(self.G, i, weight="dist")
            for j in range(P):
                if i == j:
                    continue
                if j not in caminos:
                    raise ValueError("El punto %d no es alcanzable desde %d" % (j, i))
                pts = [self.pos[n] for n in caminos[j]]
                self.camino[i, j] = pts
                d = sum(distancia(pts[t], pts[t + 1]) for t in range(len(pts) - 1))
                r = sum(self.riesgo_segmento(pts[t], pts[t + 1]) for t in range(len(pts) - 1))
                dx = self.pois[j][0] - self.pois[i][0]
                dy = self.pois[j][1] - self.pois[i][1]
                c = self.k * (d - self.alfa * (self.viento[0] * dx + self.viento[1] * dy))
                self.D[i][j], self.R[i][j], self.C[i][j] = d, r, c
        # Bateria minima con la que hay que llegar a j para poder ir despues
        # a algun cargador (por la desigualdad triangular de los tramos, si no
        # llega directamente, tampoco llega pasando por otro sitio).
        self.reserva = [0.0] * P
        for j in range(P):
            if j not in self.cargadores:
                self.reserva[j] = min(self.C[j][h] for h in self.cargadores)
        pares = [(i, j) for i in range(P) for j in range(P) if i != j]
        self.d_media = sum(self.D[i][j] for i, j in pares) / len(pares)
        self.r_media = sum(self.R[i][j] for i, j in pares) / len(pares)

    # ------------------------------------------------------------------
    def decodificar(self, orden):
        """Convierte un orden de destinos en una ruta completa.

        Regla de recarga (voraz y determinista): se vuela directo al
        siguiente punto si se llega con la reserva suficiente para alcanzar
        luego un cargador. Si no, se intercala el cargador (estacion o
        vuelta al hub) que menos distancia anade y que permite llegar. Devuelve (ruta, (d, r, k)) o
        None si no hay forma de cumplir la bateria.
        """
        D, R, C, B, reserva = self.D, self.R, self.C, self.B, self.reserva
        ruta = [0]
        b = B
        d = r = 0.0
        k = 0
        i = 0
        for j in list(orden) + [0]:
            if b - C[i][j] >= reserva[j] - 1e-9:
                b -= C[i][j]
                d += D[i][j]
                r += R[i][j]
            else:
                mejor = None
                for s in self.cargadores:
                    if s == i or s == j:
                        continue
                    if C[i][s] <= b + 1e-9 and B - C[s][j] >= reserva[j] - 1e-9:
                        extra = D[i][s] + D[s][j]
                        if mejor is None or extra < mejor[0]:
                            mejor = (extra, s)
                if mejor is None:
                    return None
                s = mejor[1]
                ruta.append(s)
                d += D[i][s] + D[s][j]
                r += R[i][s] + R[s][j]
                k += 1
                b = B - C[s][j]
            ruta.append(j)
            i = j
        return ruta, (d, r, k)

    def evaluar_ruta(self, ruta):
        """Comprueba una ruta completa y calcula sus objetivos.

        Lanza ValueError si no empieza y acaba en el hub, si no visita cada
        destino una vez, si la bateria baja de cero o si algun segmento
        cruza una zona no-fly."""
        if ruta[0] != 0 or ruta[-1] != 0:
            raise ValueError("La ruta debe empezar y acabar en el hub")
        visitas = [n for n in ruta if 1 <= n <= self.N]
        if sorted(visitas) != self.destinos:
            raise ValueError("Cada destino debe visitarse una sola vez")
        b = self.B
        d = r = 0.0
        k = 0
        ultimo = len(ruta) - 2
        for t_idx, (a, c) in enumerate(zip(ruta, ruta[1:])):
            pts = self.camino[a, c]
            for t in range(len(pts) - 1):
                if self.corta_zona(pts[t], pts[t + 1]):
                    raise ValueError("El tramo %d->%d cruza una zona no-fly" % (a, c))
            b -= self.C[a][c]
            if b < -1e-9:
                raise ValueError("Bateria agotada en el tramo %d->%d" % (a, c))
            d += self.D[a][c]
            r += self.R[a][c]
            if c in self.cargadores:
                b = self.B
                if t_idx != ultimo:      # la llegada final al hub no cuenta
                    k += 1
        return d, r, k
