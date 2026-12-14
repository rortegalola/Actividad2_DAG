"""Metricas (hipervolumen y diversidad), tablas y graficas.

Uso: python3 graficas.py [carpeta_resultados]

Normalizacion por instancia: se juntan todos los frentes de los tres
algoritmos y las cinco replicas; el ideal y el nadir de esa union fijan la
escala [0, 1] de cada objetivo. El punto de referencia del hipervolumen es
(1.1, 1.1, 1.1) en ese espacio. El frente de referencia es el conjunto de
no dominadas de la union (para N = 10 coincide con el exacto).
"""
import csv
import json
import os
import statistics as st
import sys

from comun.dibujo import COLORES, NOMBRES, dibujar_mapa, plt
from comun.instancia import cargar
from comun.modelo import Problema
from comun.pareto import diversidad, hipervolumen_3d, no_dominadas, normalizar

ALGS = ("exact_bb", "geo_heuristic", "metaheuristic")
TAMANOS = (10, 15, 20, 25)
REF = (1.1, 1.1, 1.1)
MARCAS = {1: "o", 2: "s", 3: "^", 4: "D", 5: "v", 6: "P", 7: "X", 8: "*"}


def leer_frente(carpeta, n, alg, r):
    with open(os.path.join(carpeta, "frentes", "n%d_%s_r%d.json" % (n, alg, r))) as f:
        return [(tuple(s["objetivos"]), s["ruta"]) for s in json.load(f)]


def fmt(x, dec=2):
    s = "{:,.{d}f}".format(x, d=dec)
    return s.replace(",", " ").replace(".", ",")


def main(carpeta="resultados"):
    with open(os.path.join(carpeta, "medidas.csv")) as f:
        medidas = list(csv.DictReader(f))
    reps = sorted(set(int(m["replica"]) for m in medidas))

    frentes, metricas = {}, []
    for n in TAMANOS:
        union = []
        for alg in ALGS:
            for r in reps:
                frentes[n, alg, r] = leer_frente(carpeta, n, alg, r)
                union += frentes[n, alg, r]
        todos = [f for f, _ in union]
        ideal = [min(f[i] for f in todos) for i in range(3)]
        nadir = [max(f[i] for f in todos) for i in range(3)]
        ref_frente = no_dominadas(union)
        hv_ref = hipervolumen_3d(normalizar([f for f, _ in ref_frente], ideal, nadir), REF)
        frentes[n, "ref"] = ref_frente
        for alg in ALGS:
            for r in reps:
                fr = [f for f, _ in frentes[n, alg, r]]
                fn = normalizar(fr, ideal, nadir)
                hv = hipervolumen_3d(fn, REF)
                en_ref = sum(any(all(abs(a - b) < 1e-6 for a, b in zip(f, g))
                                 for g, _ in ref_frente) for f in fr)
                metricas.append({"N": n, "algoritmo": alg, "replica": r,
                                 "hipervolumen": hv, "hv_relativo": hv / hv_ref,
                                 "diversidad": diversidad(fn), "soluciones": len(fr),
                                 "en_frente_referencia": en_ref,
                                 "min_distancia": min(f[0] for f in fr),
                                 "min_riesgo": min(f[1] for f in fr),
                                 "min_recargas": min(f[2] for f in fr)})
    with open(os.path.join(carpeta, "metricas.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(metricas[0].keys()))
        w.writeheader()
        w.writerows(metricas)

    def serie(lista, n, alg, campo):
        return [float(x[campo]) for x in lista if int(x["N"]) == n and x["algoritmo"] == alg]

    def media(lista, n, alg, campo):
        return st.mean(serie(lista, n, alg, campo))

    def desv(lista, n, alg, campo):
        v = serie(lista, n, alg, campo)
        return st.stdev(v) if len(v) > 1 else 0.0

    # ---------------- Tablas en Markdown ----------------
    lineas = ["## Tiempo medio de CPU (5 réplicas) y memoria pico\n",
              "| N | Algoritmo | Tiempo medio (s) | Desv. (s) | Memoria pico (KiB) | ¿BB exacto? |",
              "|---|---|---|---|---|---|"]
    for n in TAMANOS:
        for alg in ALGS:
            filas = [m for m in medidas if int(m["N"]) == n and m["algoritmo"] == alg]
            exacto = "" if alg != "exact_bb" else (
                "sí" if all(m["completo"] == "True" for m in filas) else "no (límite)")
            lineas.append("| %d | %s | %s | %s | %s | %s |" % (
                n, NOMBRES[alg], fmt(media(medidas, n, alg, "tiempo_s"), 4),
                fmt(desv(medidas, n, alg, "tiempo_s"), 4),
                fmt(float(filas[0]["memoria_kib"]), 1), exacto))
    lineas += ["\n## Calidad de los frentes (media de 5 réplicas)\n",
               "| N | Algoritmo | Soluciones | HV | Desv. HV | HV / HV ref. | Diversidad | En frente ref. | Mín. distancia | Mín. riesgo | Mín. recargas |",
               "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in TAMANOS:
        for alg in ALGS:
            lineas.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                n, NOMBRES[alg], fmt(media(metricas, n, alg, "soluciones"), 1),
                fmt(media(metricas, n, alg, "hipervolumen"), 3),
                fmt(desv(metricas, n, alg, "hipervolumen"), 3),
                fmt(media(metricas, n, alg, "hv_relativo"), 3),
                fmt(media(metricas, n, alg, "diversidad"), 3),
                fmt(media(metricas, n, alg, "en_frente_referencia"), 1),
                fmt(media(metricas, n, alg, "min_distancia"), 1),
                fmt(media(metricas, n, alg, "min_riesgo"), 2),
                fmt(media(metricas, n, alg, "min_recargas"), 1)))
    with open(os.path.join(carpeta, "tablas.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))

    # ---------------- Graficas ----------------
    plt.rcParams.update({"font.size": 9})
    x = list(TAMANOS)

    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for alg in ALGS:
        ax.errorbar(x, [media(medidas, n, alg, "tiempo_s") for n in x],
                    yerr=[desv(medidas, n, alg, "tiempo_s") for n in x],
                    marker="o", capsize=3, color=COLORES[alg], label=NOMBRES[alg])
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xlabel("N (destinos)")
    ax.set_ylabel("Tiempo medio de CPU (s, escala log)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(carpeta, "tiempo_vs_n.png"), dpi=200)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.2))
    ancho = 0.26
    for k, alg in enumerate(ALGS):
        pos = [i + (k - 1) * ancho for i in range(len(x))]
        axs[0].bar(pos, [media(metricas, n, alg, "hipervolumen") for n in x], ancho,
                   yerr=[desv(metricas, n, alg, "hipervolumen") for n in x], capsize=3,
                   color=COLORES[alg], label=NOMBRES[alg])
        axs[1].bar(pos, [media(metricas, n, alg, "diversidad") for n in x], ancho,
                   yerr=[desv(metricas, n, alg, "diversidad") for n in x], capsize=3,
                   color=COLORES[alg], label=NOMBRES[alg])
    for ax, tit in ((axs[0], "Hipervolumen dominado (ref. 1,1)"),
                    (axs[1], "Diversidad (distancia media entre soluciones)")):
        ax.set_xticks(range(len(x)))
        ax.set_xticklabels(["N=%d" % n for n in x])
        ax.set_title(tit, fontsize=9)
        ax.grid(alpha=0.3, axis="y")
    axs[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(carpeta, "hv_diversidad.png"), dpi=200)
    plt.close(fig)

    fig, axs = plt.subplots(2, 2, figsize=(8.6, 5.6))
    for ax, n in zip(axs.flat, x):
        ks = set()
        for alg in ALGS:
            pts = frentes[n, alg, 1]
            for f, _ in pts:
                ks.add(f[2])
                ax.scatter(f[0], f[1], marker=MARCAS.get(f[2], "o"), s=26,
                           facecolor="none" if alg == "exact_bb" else COLORES[alg],
                           edgecolor=COLORES[alg], linewidth=1.1, alpha=0.85)
        ax.set_title("N = %d" % n, fontsize=9)
        ax.set_xlabel("Distancia (km)")
        ax.set_ylabel("Riesgo acumulado")
        ax.grid(alpha=0.3)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=COLORES[a], label=NOMBRES[a],
                markerfacecolor="none" if a == "exact_bb" else COLORES[a]) for a in ALGS]
    h += [Line2D([], [], marker=MARCAS[k], ls="", color="gray", label="%d recarga%s" % (k, "" if k == 1 else "s"))
          for k in sorted(MARCAS) if any(f[2] == k for key, fr in frentes.items()
                                         if key[-1] == 1 for f, _ in fr)]
    fig.legend(handles=h, loc="lower center", ncol=4, fontsize=7.5, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(carpeta, "frentes.png"), dpi=200)
    plt.close(fig)

    # Las tres graficas que pide el enunciado en una sola figura.
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.0))
    for k, alg in enumerate(ALGS):
        axs[0].errorbar(x, [media(medidas, n, alg, "tiempo_s") for n in x],
                        yerr=[desv(medidas, n, alg, "tiempo_s") for n in x],
                        marker="o", ms=4, capsize=3, color=COLORES[alg], label=NOMBRES[alg])
        pos = [i + (k - 1) * ancho for i in range(len(x))]
        axs[1].bar(pos, [media(metricas, n, alg, "hipervolumen") for n in x], ancho,
                   yerr=[desv(metricas, n, alg, "hipervolumen") for n in x], capsize=2,
                   color=COLORES[alg])
        axs[2].bar(pos, [media(metricas, n, alg, "diversidad") for n in x], ancho,
                   yerr=[desv(metricas, n, alg, "diversidad") for n in x], capsize=2,
                   color=COLORES[alg])
    axs[0].set_yscale("log")
    axs[0].set_xticks(x)
    axs[0].set_xlabel("N (destinos)")
    axs[0].set_title("Tiempo medio de CPU (s, log)", fontsize=9)
    axs[0].grid(alpha=0.3, which="both")
    for ax, tit in ((axs[1], "Hipervolumen dominado"), (axs[2], "Diversidad del frente")):
        ax.set_xticks(range(len(x)))
        ax.set_xticklabels([str(n) for n in x])
        ax.set_xlabel("N (destinos)")
        ax.set_title(tit, fontsize=9)
        ax.grid(alpha=0.3, axis="y")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(carpeta, "resumen_metricas.png"), dpi=200)
    plt.close(fig)

    # Mapa de la instancia N = 15 con las dos rutas extremas del frente de referencia.
    prob = Problema(cargar("instancias/n15.json"))
    ref = frentes[15, "ref"]
    rmin_d = min(ref, key=lambda s: (s[0][0], s[0][1]))
    rmin_r = min(ref, key=lambda s: (s[0][1], s[0][0]))
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 4.4))
    dibujar_mapa(axs[0], prob, aristas=True,
                 titulo="Grafo navegable (gris) y pares bloqueados (rojo)")
    dibujar_mapa(axs[1], prob, aristas=False, rutas=[
        (rmin_d[1], "#2a6fdb", "Mín. distancia: %.1f km, R=%.2f, %d rec." % rmin_d[0]),
        (rmin_r[1], "#1a9e5c", "Mín. riesgo: %.1f km, R=%.2f, %d rec." % rmin_r[0])],
        titulo="Rutas extremas del frente (N = 15)")
    h0, l0 = axs[0].get_legend_handles_labels()
    h1, l1 = axs[1].get_legend_handles_labels()
    fig.legend(h1[:2] + h0, l1[:2] + l0, loc="lower center", ncol=3, fontsize=7,
               frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(carpeta, "mapa_n15.png"), dpi=200)
    plt.close(fig)
    print("Graficas guardadas en", carpeta)


if __name__ == "__main__":
    main(*sys.argv[1:])
