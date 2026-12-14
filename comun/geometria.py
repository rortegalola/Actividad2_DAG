"""Primitivas geometricas del tema 7.

Todo trabaja con puntos (x, y) en el plano. Las zonas no-fly son poligonos
convexos dados como lista de vertices en orden.
"""
import math

EPS = 1e-9


def orient(a, b, c):
    """Orientacion de tres puntos con el producto vectorial.

    Devuelve 1 si c queda a la izquierda de a->b, -1 si queda a la derecha
    y 0 si los tres estan alineados.
    """
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(v) < EPS:
        return 0
    return 1 if v > 0 else -1


def en_segmento(a, b, c):
    """Supone a, b, c alineados. Dice si c cae dentro del segmento a-b."""
    return (min(a[0], b[0]) - EPS <= c[0] <= max(a[0], b[0]) + EPS and
            min(a[1], b[1]) - EPS <= c[1] <= max(a[1], b[1]) + EPS)


def segmentos_se_cortan(p1, p2, q1, q2):
    """True si los segmentos p1-p2 y q1-q2 tienen algun punto en comun.

    Caso general: los extremos de cada segmento quedan a lados opuestos de
    la recta del otro. Casos especiales: puntos alineados que caen sobre el
    otro segmento (tocar un extremo o solaparse cuenta como corte).
    """
    o1 = orient(p1, p2, q1)
    o2 = orient(p1, p2, q2)
    o3 = orient(q1, q2, p1)
    o4 = orient(q1, q2, p2)
    if o1 != o2 and o3 != o4:
        return True
    if o1 == 0 and en_segmento(p1, p2, q1):
        return True
    if o2 == 0 and en_segmento(p1, p2, q2):
        return True
    if o3 == 0 and en_segmento(q1, q2, p1):
        return True
    if o4 == 0 and en_segmento(q1, q2, p2):
        return True
    return False


def punto_en_poligono(p, poli):
    """Test del rayo: cuenta cuantas aristas cruza una semirrecta horizontal."""
    x, y = p
    dentro = False
    n = len(poli)
    for i in range(n):
        x1, y1 = poli[i]
        x2, y2 = poli[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xc > x:
                dentro = not dentro
    return dentro


def segmento_cruza_poligono(p, q, poli):
    """True si el segmento p-q toca el borde del poligono o entra en el."""
    n = len(poli)
    for i in range(n):
        if segmentos_se_cortan(p, q, poli[i], poli[(i + 1) % n]):
            return True
    # Sin cortar el borde, solo puede estar entero dentro.
    medio = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return punto_en_poligono(medio, poli)


def distancia(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def dist_punto_segmento(p, a, b):
    """Distancia de p al segmento a-b (proyeccion recortada a [0, 1])."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    if l2 < EPS:
        return distancia(p, a)
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def dist_segmento_segmento(p1, p2, q1, q2):
    if segmentos_se_cortan(p1, p2, q1, q2):
        return 0.0
    return min(dist_punto_segmento(p1, q1, q2), dist_punto_segmento(p2, q1, q2),
               dist_punto_segmento(q1, p1, p2), dist_punto_segmento(q2, p1, p2))


def dist_segmento_poligono(p, q, poli):
    if segmento_cruza_poligono(p, q, poli):
        return 0.0
    n = len(poli)
    return min(dist_segmento_segmento(p, q, poli[i], poli[(i + 1) % n])
               for i in range(n))


def envolvente_convexa(puntos):
    """Cadena monotona de Andrew, O(n log n). Devuelve los indices en
    sentido antihorario."""
    idx = sorted(range(len(puntos)), key=lambda i: puntos[i])
    if len(idx) <= 2:
        return idx

    def cruz(o, a, b):
        return ((puntos[a][0] - puntos[o][0]) * (puntos[b][1] - puntos[o][1]) -
                (puntos[a][1] - puntos[o][1]) * (puntos[b][0] - puntos[o][0]))

    inf, sup = [], []
    for i in idx:
        while len(inf) >= 2 and cruz(inf[-2], inf[-1], i) <= 0:
            inf.pop()
        inf.append(i)
    for i in reversed(idx):
        while len(sup) >= 2 and cruz(sup[-2], sup[-1], i) <= 0:
            sup.pop()
        sup.append(i)
    return inf[:-1] + sup[:-1]


def vertices_desplazados(poli, margen):
    """Copia de los vertices de un poligono convexo empujados hacia fuera
    a lo largo de la bisectriz, de forma que quedan a 'margen' de las dos
    aristas que llegan a cada vertice. Sirven de puntos de paso para rodear
    la zona sin tocarla."""
    n = len(poli)
    # Orientacion del poligono para saber hacia donde apunta la normal exterior.
    area2 = sum(poli[i][0] * poli[(i + 1) % n][1] - poli[(i + 1) % n][0] * poli[i][1]
                for i in range(n))
    s = 1 if area2 > 0 else -1
    res = []
    for i in range(n):
        a, v, b = poli[i - 1], poli[i], poli[(i + 1) % n]
        normales = []
        for p, q in ((a, v), (v, b)):
            dx, dy = q[0] - p[0], q[1] - p[1]
            l = math.hypot(dx, dy)
            normales.append((s * dy / l, -s * dx / l))   # normal exterior
        bx = normales[0][0] + normales[1][0]
        by = normales[0][1] + normales[1][1]
        lb = math.hypot(bx, by)
        bx, by = bx / lb, by / lb
        cos_mitad = bx * normales[0][0] + by * normales[0][1]
        k = margen / max(cos_mitad, 0.2)
        res.append((v[0] + k * bx, v[1] + k * by))
    return res
