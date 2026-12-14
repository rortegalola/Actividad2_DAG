"""Validacion del analisis teorico contando operaciones (no depende de la
maquina).

1. Ramificacion y poda. Con m destinos y H cargadores (hub + estaciones),
   el arbol completo sin podas ni bateria tiene:
       V_0 = 1,  V_1 = m*H,  V_{t+1} = V_t * (m - t) * (H + 1)  (t >= 1)
       nodos = sum_t V_t + H * V_m     (H formas de volver al hub)
   Es del orden de m! * (H+1)^m. Se comprueba que el recorrido sin podas
   cuenta exactamente esos nodos y se mide cuanto recortan las podas.
2. Heuristica geometrica: evaluaciones de insercion (~ m^3/6 por peso) y
   de 2-opt (~ m^2/2 por pasada).
3. Recocido: el numero de evaluaciones es el presupuesto fijado.
"""
import csv
import sys
import time

from comun.instancia import cargar
from comun.modelo import Problema
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa


def nodos_teoricos(m, H):
    V = [1, m * H]
    for t in range(1, m):
        V.append(V[-1] * (m - t) * (H + 1))
    return sum(V) + H * V[m]


def subinstancia(base, m):
    inst = dict(base)
    inst["destinos"] = base["destinos"][:m]
    return inst


def main(salida="resultados/conteo.csv"):
    base = cargar("instancias/n10.json")
    filas = []
    print("Ramificacion y poda (instancia n10 recortada a m destinos, H = 5 cargadores)")
    print("  m   arbol completo   sin podas (medido)   solo bateria   todas las podas   % del arbol")
    for m in range(3, 11):
        prob = Problema(subinstancia(base, m))
        H = len(prob.cargadores)
        teor = nodos_teoricos(m, H)
        sin = bb.resolver(prob, podas=False, con_bateria=False)["nodos"] if m <= 4 else None
        bat = bb.resolver(prob, podas=False)["nodos"] if m <= 5 else None
        t = time.process_time()
        con = bb.resolver(prob, limite_s=600)
        tcon = time.process_time() - t
        filas.append({"m": m, "H": H, "arbol_completo": teor, "sin_podas": sin,
                      "solo_bateria": bat, "con_podas": con["nodos"],
                      "podas_bateria": con["podas"]["bateria"],
                      "podas_cota": con["podas"]["cota"],
                      "podas_etiqueta": con["podas"]["etiqueta"],
                      "porcentaje": 100.0 * con["nodos"] / teor,
                      "tiempo_podas_s": round(tcon, 3),
                      "soluciones": len(con["frente"])})
        print("  %2d %16.3e %20s %14s %17d %12.2e   podas bat/cota/etiq: %d / %d / %d" % (
            m, teor, sin if sin is not None else "-", bat if bat is not None else "-",
            con["nodos"], 100.0 * con["nodos"] / teor, con["podas"]["bateria"],
            con["podas"]["cota"], con["podas"]["etiqueta"]), flush=True)
        if sin is not None:
            assert sin == teor, "el conteo sin podas no coincide con la formula"

    print("\nHeuristica geometrica y recocido (instancias n10..n25)")
    print("  N   ops geo   ops/N^3   evaluaciones SA")
    for n in (10, 15, 20, 25):
        prob = Problema(cargar("instancias/n%d.json" % n))
        ops = geo.resolver(prob)["operaciones"]
        ev = sa.resolver(prob, semilla=1)["evaluaciones"]
        filas.append({"m": n, "geo_ops": ops, "geo_ops_N3": ops / n ** 3, "sa_eval": ev})
        print("  %2d %9d %9.3f %12d" % (n, ops, ops / n ** 3, ev))

    campos = ["m", "H", "arbol_completo", "sin_podas", "solo_bateria", "con_podas",
              "podas_bateria", "podas_cota", "podas_etiqueta",
              "porcentaje", "tiempo_podas_s", "soluciones", "geo_ops", "geo_ops_N3", "sa_eval"]
    with open(salida, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)
    print("Conteo guardado en", salida)


if __name__ == "__main__":
    main(*sys.argv[1:])
