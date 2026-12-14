"""Juego de pruebas. Ejecutar desde la raiz: python3 -m unittest -v"""
import itertools
import math
import random
import unittest

from comun import geometria as g
from comun.instancia import cargar
from comun.modelo import Problema
from comun.pareto import (Archivo, crowding, diversidad, domina, hipervolumen_2d,
                          hipervolumen_3d, no_dominadas)
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa


class TestGeometria(unittest.TestCase):
    def test_casos_de_clase(self):
        # Los mismos casos limite que vimos en el cuaderno de clase.
        self.assertTrue(g.segmentos_se_cortan((0, 0), (4, 4), (0, 4), (4, 0)))   # cruce en X
        self.assertTrue(g.segmentos_se_cortan((0, 0), (4, 0), (4, 0), (4, 3)))   # comparten extremo
        self.assertFalse(g.segmentos_se_cortan((0, 0), (4, 0), (0, 1), (4, 1)))  # paralelos
        self.assertTrue(g.segmentos_se_cortan((0, 0), (4, 0), (2, 0), (6, 0)))   # colineales solapados
        self.assertFalse(g.segmentos_se_cortan((0, 0), (1, 0), (2, 0), (3, 0)))  # colineales separados

    def test_poligono(self):
        cuadrado = [(1, 1), (3, 1), (3, 3), (1, 3)]
        self.assertTrue(g.punto_en_poligono((2, 2), cuadrado))
        self.assertFalse(g.punto_en_poligono((4, 2), cuadrado))
        self.assertTrue(g.segmento_cruza_poligono((0, 2), (4, 2), cuadrado))
        self.assertFalse(g.segmento_cruza_poligono((0, 0), (4, 0), cuadrado))
        self.assertAlmostEqual(g.dist_segmento_poligono((0, 0), (4, 0), cuadrado), 1.0)

    def test_envolvente(self):
        pts = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (1, 0.5)]
        self.assertEqual(sorted(g.envolvente_convexa(pts)), [0, 1, 2, 3])

    def test_desplazados_fuera(self):
        cuadrado = [(1, 1), (3, 1), (3, 3), (1, 3)]
        for w in g.vertices_desplazados(cuadrado, 0.3):
            self.assertFalse(g.punto_en_poligono(w, cuadrado))
            d = min(g.dist_punto_segmento(w, cuadrado[i], cuadrado[(i + 1) % 4])
                    for i in range(4))
            self.assertGreaterEqual(d, 0.3 - 1e-9)


class TestPareto(unittest.TestCase):
    def test_dominancia(self):
        self.assertTrue(domina((1, 1, 0), (1, 2, 0)))
        self.assertFalse(domina((1, 1, 0), (1, 1, 0)))
        self.assertFalse(domina((1, 3, 0), (2, 1, 0)))
        frente = no_dominadas([((1, 3, 0), "a"), ((2, 1, 0), "b"), ((2, 3, 0), "c"),
                               ((1, 3, 0), "d")])
        self.assertEqual(sorted(f for f, _ in frente), [(1, 3, 0), (2, 1, 0)])

    def test_hipervolumen(self):
        self.assertAlmostEqual(hipervolumen_2d([(0, 0)], (1, 1)), 1.0)
        self.assertAlmostEqual(hipervolumen_2d([(0, 0.5), (0.5, 0)], (1, 1)), 0.75)
        self.assertAlmostEqual(hipervolumen_3d([(0, 0, 0)], (1, 1, 1)), 1.0)
        # Dos cajas: (0.5,0.5,0)->vol 0.25 y (0,0,0.5)->vol 0.5, solape 0.125.
        self.assertAlmostEqual(hipervolumen_3d([(0.5, 0.5, 0), (0, 0, 0.5)], (1, 1, 1)), 0.625)

    def test_crowding_y_diversidad(self):
        cd = crowding([(0, 2), (1, 1), (2, 0)])
        self.assertEqual(cd[0], math.inf)
        self.assertAlmostEqual(cd[1], 2.0)
        self.assertAlmostEqual(diversidad([(0, 0), (3, 4)]), 5.0)
        a = Archivo(maximo=3)
        for f in [(0, 4), (1, 3), (1.1, 2.9), (2, 2), (4, 0)]:
            a.anadir(f, [])
        self.assertEqual(len(a.sols), 3)


def instancia_pequena(m, estaciones):
    inst = cargar("instancias/n6.json")
    inst["destinos"] = inst["destinos"][:m]
    inst["estaciones"] = inst["estaciones"][:estaciones]
    return inst


class TestModelo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prob = Problema(cargar("instancias/n10.json"))

    def test_grafo_no_cruza_zonas(self):
        p = self.prob
        for u, v in p.G.edges:
            self.assertFalse(p.corta_zona(p.pos[u], p.pos[v]))
        for u, v in p.aristas_bloqueadas:
            self.assertTrue(p.corta_zona(p.pois[u], p.pois[v]))

    def test_pesos(self):
        p = self.prob
        for i in range(p.P):
            for j in range(p.P):
                if i == j:
                    continue
                self.assertAlmostEqual(p.D[i][j], p.D[j][i], places=9)
                self.assertGreaterEqual(p.D[i][j], g.distancia(p.pois[i], p.pois[j]) - 1e-9)
                self.assertGreater(p.C[i][j], 0)
                self.assertLessEqual(p.R[i][j], len(p.camino[i, j]) - 1 + 1e-9)
        # El viento hace el grafo dirigido: ida y vuelta no consumen lo mismo.
        self.assertTrue(any(abs(p.C[i][j] - p.C[j][i]) > 1e-6
                            for i in range(p.P) for j in range(p.P) if i != j))

    def test_desigualdad_triangular(self):
        p = self.prob
        for i, j, k in itertools.permutations(range(p.P), 3):
            self.assertLessEqual(p.D[i][k], p.D[i][j] + p.D[j][k] + 1e-9)
            self.assertLessEqual(p.C[i][k], p.C[i][j] + p.C[j][k] + 1e-9)

    def test_decodificar(self):
        p = self.prob
        rng = random.Random(7)
        for _ in range(100):
            orden = p.destinos[:]
            rng.shuffle(orden)
            ruta, f = p.decodificar(orden)
            f2 = p.evaluar_ruta(ruta)
            self.assertAlmostEqual(f[0], f2[0])
            self.assertAlmostEqual(f[1], f2[1])
            self.assertEqual(f[2], f2[2])


class TestAlgoritmos(unittest.TestCase):
    def test_bb_igual_a_fuerza_bruta(self):
        # Con 4 destinos y 2 estaciones se puede recorrer el arbol entero.
        prob = Problema(instancia_pequena(4, 2))
        exacto = bb.resolver(prob, podas=True)
        bruto = bb.resolver(prob, podas=False)
        self.assertTrue(exacto["completo"] and bruto["completo"])
        a = sorted(tuple(round(x, 6) for x in f) for f, _ in exacto["frente"])
        b = sorted(tuple(round(x, 6) for x in f) for f, _ in bruto["frente"])
        self.assertEqual(a, b)
        self.assertLess(exacto["nodos"], bruto["nodos"])

    def test_rutas_validas_y_no_mejores_que_el_exacto(self):
        prob = Problema(cargar("instancias/n6.json"))
        exacto = bb.resolver(prob)
        self.assertTrue(exacto["completo"])
        ex = [f for f, _ in exacto["frente"]]
        for res in (exacto, geo.resolver(prob), sa.resolver(prob, semilla=3)):
            for f, ruta in res["frente"]:
                f2 = prob.evaluar_ruta(ruta)
                self.assertAlmostEqual(f[0], f2[0])
                self.assertAlmostEqual(f[1], f2[1])
                self.assertEqual(f[2], f2[2])
                # Ninguna solucion heuristica puede dominar al frente exacto.
                self.assertFalse(any(domina(f, e) for e in ex))

    def test_contador_de_podas_y_limite_de_nodos(self):
        prob = Problema(cargar("instancias/n6.json"))
        res = bb.resolver(prob)
        self.assertTrue(res["completo"])
        self.assertIsNone(res["motivo_corte"])
        self.assertGreater(res["podas"]["cota"], 0)
        self.assertGreater(res["podas"]["etiqueta"], 0)
        # Sin podas solo se cortan ramas por bateria.
        bruto = bb.resolver(Problema(instancia_pequena(4, 2)), podas=False)
        self.assertEqual(bruto["podas"]["cota"] + bruto["podas"]["etiqueta"], 0)
        # Con limite de nodos se detiene y lo dice; el resultado no depende
        # de la maquina, asi que dos ejecuciones dan lo mismo.
        a = bb.resolver(prob, limite_nodos=2000)
        b = bb.resolver(prob, limite_nodos=2000)
        self.assertFalse(a["completo"])
        self.assertEqual(a["motivo_corte"], "nodos")
        self.assertLess(a["nodos"], 2000 + 10)
        self.assertEqual([f for f, _ in a["frente"]], [f for f, _ in b["frente"]])

    def test_historial_no_cambia_el_frente(self):
        prob = Problema(cargar("instancias/n6.json"))
        a = sa.resolver(prob, semilla=2, evaluaciones=3000)
        b = sa.resolver(prob, semilla=2, evaluaciones=3000, historial=True, ventana=100)
        self.assertEqual([f for f, _ in a["frente"]], [f for f, _ in b["frente"]])
        for h in b["historial"]:
            self.assertEqual(h["mejor"], sorted(h["mejor"], reverse=True))
            self.assertTrue(all(0 <= x <= 1 for x in h["aceptacion_peores"]))

    def test_sa_reproducible(self):
        prob = Problema(cargar("instancias/n6.json"))
        a = sa.resolver(prob, semilla=5, evaluaciones=3000)
        b = sa.resolver(prob, semilla=5, evaluaciones=3000)
        self.assertEqual([f for f, _ in a["frente"]], [f for f, _ in b["frente"]])


if __name__ == "__main__":
    unittest.main()
