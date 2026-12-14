"""Prueba de la temperatura inicial del recocido (T0 = 0,5; 2; 5).

Uso: python3 temperatura.py [carpeta_resultados]

Para N = 10 y 25 y las semillas 1..5 mide la tasa media de aceptacion de
vecinos peores en la primera ventana (500 pasos) y el hipervolumen
relativo al frente de referencia (no dominadas de los frentes guardados en
resultados/frentes mas el frente nuevo). Necesita haber ejecutado antes
experimentos.py.
"""
import csv
import glob
import json
import os
import sys

from comun.instancia import cargar
from comun.modelo import Problema
from comun.pareto import hipervolumen_3d, no_dominadas, normalizar
from metaheuristic import sa

REF = (1.1, 1.1, 1.1)


def main(carpeta="resultados"):
    filas = []
    for n in (10, 25):
        prob = Problema(cargar("instancias/n%d.json" % n))
        guardados = []
        for f in glob.glob(os.path.join(carpeta, "frentes", "n%d_*.json" % n)):
            guardados += [tuple(s["objetivos"]) for s in json.load(open(f))]
        for t0 in (0.5, 2.0, 5.0):
            for semilla in range(1, 6):
                r = sa.resolver(prob, semilla, t0=t0, historial=True)
                fr = [f for f, _ in r["frente"]]
                todos = guardados + fr
                ideal = [min(x[i] for x in todos) for i in range(3)]
                nadir = [max(x[i] for x in todos) for i in range(3)]
                ref = [f for f, _ in no_dominadas([(x, None) for x in todos])]
                hv = hipervolumen_3d(normalizar(fr, ideal, nadir), REF)
                hv_ref = hipervolumen_3d(normalizar(ref, ideal, nadir), REF)
                acept = sum(h["aceptacion_peores"][0] for h in r["historial"]) / len(r["historial"])
                filas.append({"N": n, "T0": t0, "semilla": semilla,
                              "aceptacion_inicial": round(acept, 3),
                              "hv_relativo": round(hv / hv_ref, 3)})
                print(filas[-1], flush=True)
    with open(os.path.join(carpeta, "temperatura_sa.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main(*sys.argv[1:])
