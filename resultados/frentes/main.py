"""Punto de entrada: resuelve una instancia .json con los tres algoritmos.

Uso:  python3 main.py instancias/n10.json [limite_bb_s] [semilla_sa] [limite_bb_nodos]

Imprime el frente de Pareto de cada algoritmo (distancia, riesgo,
recargas y ruta) y guarda en resultados/ un mapa con la ruta de menor
distancia de cada uno.
"""
import os
import sys
import time

from comun.instancia import cargar
from comun.modelo import Problema
from comun.dibujo import COLORES, NOMBRES, dibujar_mapa, plt
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa


def resolver_todo(prob, limite_bb=30.0, semilla=1, limite_nodos=None):
    res = {}
    t = time.process_time()
    res["geo_heuristic"] = geo.resolver(prob)
    res["geo_heuristic"]["tiempo"] = time.process_time() - t
    t = time.process_time()
    semilla_bb = geo.resolver(prob)["frente"]
    res["exact_bb"] = bb.resolver(prob, limite_s=limite_bb, semilla_archivo=semilla_bb,
                                   limite_nodos=limite_nodos)
    res["exact_bb"]["tiempo"] = time.process_time() - t
    t = time.process_time()
    res["metaheuristic"] = sa.resolver(prob, semilla=semilla)
    res["metaheuristic"]["tiempo"] = time.process_time() - t
    return res


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    ruta_inst = sys.argv[1]
    limite = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    limite_nodos = int(sys.argv[4]) if len(sys.argv) > 4 and int(sys.argv[4]) > 0 else None
    inst = cargar(ruta_inst)
    prob = Problema(inst)
    print("Instancia %s: %d destinos, %d estaciones, %d zonas no-fly" %
          (inst["nombre"], prob.N, prob.S, len(prob.zonas)))
    print("Grafo navegable: %d nodos, %d aristas; %d pares de puntos sin visión directa"
          % (prob.G.number_of_nodes(), prob.G.number_of_edges(),
             len(prob.aristas_bloqueadas)))
    res = resolver_todo(prob, limite, semilla, limite_nodos)
    for alg in ("exact_bb", "geo_heuristic", "metaheuristic"):
        r = res[alg]
        extra = ""
        if alg == "exact_bb":
            p = r["podas"]
            extra = ", %d nodos, %s\n  podas: %d por bateria, %d por cota, %d por etiqueta" % (
                r["nodos"], "frente exacto" if r["completo"]
                else "cortado por " + r["motivo_corte"],
                p["bateria"], p["cota"], p["etiqueta"])
        print("\n%s (%s): %.4f s, %d soluciones%s" % (NOMBRES[alg], alg, r["tiempo"],
                                                    len(r["frente"]), extra))
        print("  distancia   riesgo  recargas  ruta")
        for f, ruta in r["frente"]:
            prob.evaluar_ruta(ruta)          # comprueba que la ruta es valida
            print("  %8.2f  %7.3f  %8d  %s" % (f[0], f[1], f[2], "-".join(map(str, ruta))))

    os.makedirs("resultados", exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    rutas = [(min(res[a]["frente"])[1], COLORES[a], NOMBRES[a]) for a in
             ("exact_bb", "geo_heuristic", "metaheuristic")]
    dibujar_mapa(ax, prob, rutas[:1], titulo="Instancia %s: ruta de menor distancia"
                 % inst["nombre"])
    ax.legend(fontsize=7, loc="best")
    salida = os.path.join("resultados", "ruta_%s.png" % inst["nombre"])
    fig.tight_layout()
    fig.savefig(salida, dpi=150)
    print("\nMapa guardado en", salida)


if __name__ == "__main__":
    main()
