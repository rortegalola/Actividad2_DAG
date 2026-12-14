"""Convergencia del recocido simulado (la grafica que vimos en clase).

Uso: python3 convergencia.py instancias/n15.json resultados [semilla]

Para cada una de las 6 cadenas (un lambda cada una) dibuja:
  - el mejor coste escalar f_lambda encontrado hasta cada paso,
  - la tasa de aceptacion de vecinos peores en ventanas de 500 pasos,
    que debe caer a medida que baja la temperatura.
"""
import csv
import os
import sys

from comun.dibujo import plt
from comun.instancia import cargar
from comun.modelo import Problema
from metaheuristic import sa


def main(ruta_inst="instancias/n15.json", carpeta="resultados", semilla=1):
    prob = Problema(cargar(ruta_inst))
    res = sa.resolver(prob, semilla=int(semilla), historial=True)
    hist = res["historial"]
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.3))
    cmap = plt.get_cmap("viridis")
    filas = []
    for c, h in enumerate(hist):
        color = cmap(c / max(1, len(hist) - 1))
        etiqueta = "λ = %.1f" % h["lambda"]
        # Se divide entre el coste inicial para poder comparar cadenas.
        base = h["mejor"][0]
        axs[0].plot(h["paso"], [v / base for v in h["mejor"]], color=color, label=etiqueta)
        axs[1].plot(h["paso"], h["aceptacion_peores"], color=color, label=etiqueta)
        for i in range(len(h["paso"])):
            filas.append({"lambda": h["lambda"], "paso": h["paso"][i], "mejor": h["mejor"][i],
                          "actual": h["actual"][i], "temperatura": h["temperatura"][i],
                          "aceptacion_peores": h["aceptacion_peores"][i]})
    axs[0].set_title("Mejor coste f_λ (relativo al de la ventana 1)", fontsize=9)
    axs[1].set_title("Tasa de aceptación de vecinos peores", fontsize=9)
    for ax in axs:
        ax.set_xlabel("Paso de la cadena")
        ax.grid(alpha=0.3)
    axs[1].legend(fontsize=7, ncol=2)
    fig.tight_layout()
    nombre = os.path.splitext(os.path.basename(ruta_inst))[0]
    fig.savefig(os.path.join(carpeta, "convergencia_sa_%s.png" % nombre), dpi=200)
    with open(os.path.join(carpeta, "convergencia_sa_%s.csv" % nombre), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    print("Convergencia guardada en", os.path.join(carpeta, "convergencia_sa_%s.png" % nombre))


if __name__ == "__main__":
    main(*sys.argv[1:])
