"""Mediciones: tiempo medio de 5 replicas, memoria pico y frentes.

Uso: python3 experimentos.py [carpeta_resultados] [limite_bb_s]

Para cada instancia (N = 10, 15, 20, 25) y cada algoritmo:
  - 5 replicas. El tiempo es de CPU (time.process_time). La heuristica
    geometrica tarda milisegundos, asi que en cada replica se repite hasta
    sumar 0,2 s y se divide entre las vueltas.
  - La ramificacion y poda es determinista pero tiene limite de tiempo.
  - El recocido usa la semilla 1..5 en cada replica.
  - Memoria pico con tracemalloc, en una ejecucion aparte (ralentiza).
Los frentes se guardan en resultados/frentes/ para calcular despues el
hipervolumen y la diversidad (graficas.py).
"""
import csv
import json
import os
import platform
import sys
import time
import tracemalloc

from comun.instancia import cargar
from comun.modelo import Problema
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa

TAMANOS = (10, 15, 20, 25)
REPLICAS = 5


def ejecutar(alg, prob, replica, limite):
    if alg == "exact_bb":
        # La heuristica geometrica da las cotas iniciales: su tiempo cuenta.
        semilla = geo.resolver(prob)["frente"]
        return bb.resolver(prob, limite_s=limite, semilla_archivo=semilla)
    if alg == "geo_heuristic":
        return geo.resolver(prob)
    return sa.resolver(prob, semilla=replica)


def medir_tiempo(alg, prob, replica, limite):
    vueltas = 0
    t0 = time.process_time()
    while True:
        res = ejecutar(alg, prob, replica, limite)
        vueltas += 1
        t = time.process_time() - t0
        if t >= 0.2 or alg != "geo_heuristic":
            return t / vueltas, res


def medir_memoria(alg, prob, limite):
    tracemalloc.start()
    ejecutar(alg, prob, 1, limite)
    _, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return pico / 1024


def main(carpeta="resultados", limite=30.0):
    limite = float(limite)
    os.makedirs(os.path.join(carpeta, "frentes"), exist_ok=True)
    filas = []
    for n in TAMANOS:
        prob = Problema(cargar("instancias/n%d.json" % n))
        for alg in ("geo_heuristic", "metaheuristic", "exact_bb"):
            for r in range(1, REPLICAS + 1):
                t, res = medir_tiempo(alg, prob, r, limite)
                frente = [{"objetivos": list(f), "ruta": ruta} for f, ruta in res["frente"]]
                with open(os.path.join(carpeta, "frentes", "n%d_%s_r%d.json" % (n, alg, r)),
                          "w") as f:
                    json.dump(frente, f)
                fila = {"N": n, "algoritmo": alg, "replica": r, "tiempo_s": t,
                        "soluciones": len(frente), "memoria_kib": "",
                        "nodos": res.get("nodos", ""),
                        "completo": res.get("completo", ""),
                        "podas": sum(res["podas"].values()) if "podas" in res else "",
                        "operaciones": res.get("operaciones", res.get("evaluaciones", ""))}
                filas.append(fila)
                print("N=%2d %-14s replica %d: %9.4f s, %3d soluciones %s" %
                      (n, alg, r, t, len(frente),
                       "" if alg != "exact_bb" else
                       ("(exacto)" if res["completo"] else "(cortado)")), flush=True)
            mem = medir_memoria(alg, prob, limite)
            for fila in filas:
                if fila["N"] == n and fila["algoritmo"] == alg:
                    fila["memoria_kib"] = round(mem, 1)
            print("N=%2d %-14s memoria pico: %.1f KiB" % (n, alg, mem), flush=True)

    with open(os.path.join(carpeta, "medidas.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    with open(os.path.join(carpeta, "maquina.txt"), "w") as f:
        f.write("%s | Python %s | %s\n" % (platform.platform(), platform.python_version(),
                                         platform.processor() or platform.machine()))
    print("Medidas guardadas en", os.path.join(carpeta, "medidas.csv"))


if __name__ == "__main__":
    main(*sys.argv[1:])
