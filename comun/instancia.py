"""Lectura, escritura y generacion de instancias en formato .json.

Formato:
{
  "nombre": "n10", "semilla": 2026, "lado_km": 20,
  "hub": [x, y],
  "destinos": [[x, y], ...],
  "estaciones": [[x, y], ...],
  "zonas_no_fly": [[[x, y], ...], ...],      poligonos convexos
  "dron": {"bateria": 100, "consumo_por_km": 3.0,
           "viento": [vx, vy], "alfa_viento": 0.25},
  "margen_rodeo_km": 0.3
}
"""
import json
import math
import random

from .geometria import distancia, dist_punto_segmento, punto_en_poligono


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        inst = json.load(f)
    inst["hub"] = tuple(inst["hub"])
    inst["destinos"] = [tuple(p) for p in inst["destinos"]]
    inst["estaciones"] = [tuple(p) for p in inst["estaciones"]]
    inst["zonas_no_fly"] = [[tuple(p) for p in z] for z in inst["zonas_no_fly"]]
    return inst


def guardar(inst, ruta):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(inst, f, indent=1)


def dist_punto_poligono(p, poli):
    if punto_en_poligono(p, poli):
        return 0.0
    n = len(poli)
    return min(dist_punto_segmento(p, poli[i], poli[(i + 1) % n]) for i in range(n))


def generar(n, semilla, n_zonas=4, n_estaciones=4, lado=20.0):
    """Instancia aleatoria reproducible con n destinos."""
    rng = random.Random(semilla)
    hub = (lado / 2, lado / 2)

    # Zonas no-fly: poligonos convexos (vertices sobre una circunferencia en
    # angulos ordenados), separados entre si y lejos del hub.
    zonas, centros = [], []
    while len(zonas) < n_zonas:
        c = (rng.uniform(3, lado - 3), rng.uniform(3, lado - 3))
        r = rng.uniform(1.3, 2.6)
        if distancia(c, hub) < r + 2.0:
            continue
        if any(distancia(c, c2) < r + r2 + 1.5 for c2, r2 in centros):
            continue
        k = rng.randint(4, 6)
        angulos = sorted(rng.uniform(0, 2 * math.pi) for _ in range(k))
        # Evita angulos demasiado juntos para que el poligono no degenere.
        if min((angulos[(i + 1) % k] - angulos[i]) % (2 * math.pi) for i in range(k)) < 0.5:
            continue
        poli = [(round(c[0] + r * math.cos(a), 3), round(c[1] + r * math.sin(a), 3))
                for a in angulos]
        zonas.append(poli)
        centros.append((c, r))

    def libre(p, margen, otros, sep):
        if any(dist_punto_poligono(p, z) < margen for z in zonas):
            return False
        return all(distancia(p, q) >= sep for q in otros)

    # Una estacion de recarga por cuadrante.
    estaciones = []
    for qx, qy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        if len(estaciones) == n_estaciones:
            break
        while True:
            p = (round(rng.uniform(qx * lado / 2 + 2, (qx + 1) * lado / 2 - 2), 3),
                 round(rng.uniform(qy * lado / 2 + 2, (qy + 1) * lado / 2 - 2), 3))
            if libre(p, 1.0, estaciones + [hub], 2.0):
                estaciones.append(p)
                break

    destinos = []
    while len(destinos) < n:
        p = (round(rng.uniform(0.5, lado - 0.5), 3), round(rng.uniform(0.5, lado - 0.5), 3))
        if libre(p, 0.6, destinos + estaciones + [hub], 0.8):
            destinos.append(p)

    return {
        "nombre": "n%d" % n, "semilla": semilla, "lado_km": lado,
        "hub": hub, "destinos": destinos, "estaciones": estaciones,
        "zonas_no_fly": zonas,
        "dron": {"bateria": 100.0, "consumo_por_km": 3.0,
                 "viento": [1.0, 0.3], "alfa_viento": 0.25},
        "margen_rodeo_km": 0.3,
    }
