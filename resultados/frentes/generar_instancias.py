"""Genera las instancias del experimento en instancias/*.json."""
import os
import sys

from comun.instancia import generar, guardar

SEMILLA = 2026


def main(carpeta="instancias"):
    os.makedirs(carpeta, exist_ok=True)
    for n in (6, 10, 15, 20, 25):
        inst = generar(n, SEMILLA + n)
        ruta = os.path.join(carpeta, "n%d.json" % n)
        guardar(inst, ruta)
        print("Generada", ruta)


if __name__ == "__main__":
    main(*sys.argv[1:])
