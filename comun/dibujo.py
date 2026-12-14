"""Dibujos con Matplotlib: mapa con zonas, grafo navegable y rutas."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORES = {"exact_bb": "#2a6fdb", "geo_heuristic": "#e07b00", "metaheuristic": "#1a9e5c"}
NOMBRES = {"exact_bb": "Ramificación y poda", "geo_heuristic": "Heurística geométrica",
           "metaheuristic": "Recocido simulado"}


def dibujar_mapa(ax, prob, rutas=(), aristas=True, titulo=None):
    """rutas: lista de (ruta, color, etiqueta)."""
    for z in prob.zonas:
        xs = [p[0] for p in z] + [z[0][0]]
        ys = [p[1] for p in z] + [z[0][1]]
        ax.fill(xs, ys, color="#d9534f", alpha=0.35, zorder=1)
        ax.plot(xs, ys, color="#b52b27", lw=1, zorder=1)
    if aristas:
        for u, v in prob.aristas_bloqueadas:
            p, q = prob.pois[u], prob.pois[v]
            ax.plot([p[0], q[0]], [p[1], q[1]], color="#b52b27", lw=0.3, ls="--",
                    alpha=0.35, zorder=0)
        for u, v in prob.G.edges:
            if isinstance(u, int) and isinstance(v, int):
                p, q = prob.pos[u], prob.pos[v]
                ax.plot([p[0], q[0]], [p[1], q[1]], color="#9aa5b1", lw=0.3, alpha=0.5,
                        zorder=0)
    for ruta, color, etiqueta in rutas:
        primero = True
        for a, b in zip(ruta, ruta[1:]):
            pts = prob.camino[a, b]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=1.8,
                    zorder=3, label=etiqueta if primero else None)
            primero = False
    d = prob.destinos
    ax.scatter([prob.pois[i][0] for i in d], [prob.pois[i][1] for i in d], s=28,
               color="#333333", zorder=4, label="Destino")
    for i in d:
        ax.annotate(str(i), prob.pois[i], fontsize=6, xytext=(3, 3),
                    textcoords="offset points", zorder=5)
    e = prob.estaciones
    ax.scatter([prob.pois[i][0] for i in e], [prob.pois[i][1] for i in e], marker="^",
               s=60, color="#f0ad4e", edgecolor="k", zorder=4, label="Recarga")
    ax.scatter([prob.pois[0][0]], [prob.pois[0][1]], marker="s", s=70, color="#5b2a86",
               zorder=4, label="Hub")
    ax.set_aspect("equal")
    lado = prob.inst.get("lado_km", 20)
    ax.set_xlim(0, lado)
    ax.set_ylim(0, lado)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    if titulo:
        ax.set_title(titulo, fontsize=10)
