# Actividad 2. Planificación multiobjetivo de rutas de drones

Repositorio: https://github.com/rortegalola/Actividad2_DAG

Un dron sale del hub central, entrega en N destinos (cada uno una sola vez) y vuelve al hub. El mapa tiene zonas no-fly (polígonos) que no se pueden cruzar y estaciones de recarga. Cada tramo lleva un vector de pesos ⟨distancia, riesgo, consumo de batería⟩ y se buscan las rutas no dominadas para tres objetivos a la vez: distancia total, riesgo acumulado y número de paradas de recarga.

Hay tres enfoques, cada uno en su carpeta:

- `exact_bb/`: ramificación y poda multiobjetivo. Da el frente de Pareto exacto (con N = 10 termina en unos 12 s). Para N mayores tiene un límite de tiempo y devuelve lo mejor que ha encontrado.
- `geo_heuristic/`: heurística geométrica. Grafo de visibilidad, envolvente convexa, inserción más barata y 2-opt, con 11 pesos entre distancia y riesgo. Tarda milisegundos.
- `metaheuristic/`: recocido simulado multiobjetivo con archivo de Pareto recortado por distancia de crowding (la idea de NSGA-II).

La parte común está en `comun/`: geometría del tema 7 (orientación, intersección de segmentos, punto en polígono, envolvente convexa), el modelo con el grafo navegable en NetworkX y las métricas de Pareto (dominancia, hipervolumen 3D exacto, diversidad, crowding).

## Cómo ejecutarlo

Requisitos: Python 3.8 o superior, `make` y las librerías de `requirements.txt`:

```
pip install -r requirements.txt
```

Todo con un solo comando:

```
make
```

Lanza las pruebas, regenera las instancias, hace el conteo de operaciones, los experimentos (5 réplicas por algoritmo e instancia) y las gráficas. Con el límite por defecto de 30 s tarda unos 13 minutos en un equipo rápido. Los resultados de `resultados/` se obtuvieron en mi PC (Intel Xeon W-2102, Windows 11, Python 3.11.8) con `python experimentos.py resultados 60`, es decir, con un límite de 60 s, y tardaron unos 25 minutos. Sin `make`, los pasos son: `python -m unittest -v tests.test_drones`, `python conteo.py resultados/conteo.csv`, `python experimentos.py resultados 60`, `python graficas.py resultados`, `python convergencia.py instancias/n15.json resultados` y `python temperatura.py resultados`.

Para resolver una sola instancia `.json` con los tres algoritmos:

```
make run INST=instancias/n15.json LIMITE=30 NODOS=1000000
```

Imprime el frente de cada algoritmo (distancia, riesgo, recargas y ruta), los nodos visitados y las ramas que corta cada poda de la ramificación y poda, y guarda un mapa en `resultados/ruta_<instancia>.png`. `LIMITE` es el límite de tiempo en segundos y `NODOS` un límite opcional de nodos visitados (0 = sin límite); el de nodos no depende de la máquina, así que da siempre el mismo resultado. Sin `make`: `python3 main.py instancias/n15.json 30 1 1000000` (límite en s, semilla del recocido, límite de nodos).

Otros objetivos:

```
make test          # pruebas (python3 -m unittest -v tests.test_drones)
make instancias    # regenera instancias/n6, n10, n15, n20 y n25.json
make conteo        # nodos y podas de la ramificación y poda frente a la fórmula
make experimentos  # tiempos, memoria y frentes -> resultados/
make graficas      # hipervolumen, diversidad, tablas y gráficas
make convergencia  # mejor coste y tasa de aceptación del recocido por paso
make temperatura   # recocido con T0 = 0,5; 2 y 5 -> resultados/temperatura_sa.csv
```

## Formato de instancia

```json
{
 "nombre": "n10", "semilla": 2036, "lado_km": 20.0,
 "hub": [10.0, 10.0],
 "destinos": [[x, y], ...],
 "estaciones": [[x, y], ...],
 "zonas_no_fly": [[[x, y], [x, y], ...], ...],
 "dron": {"bateria": 100.0, "consumo_por_km": 3.0,
          "viento": [1.0, 0.3], "alfa_viento": 0.25},
 "margen_rodeo_km": 0.3
}
```

Las zonas son polígonos convexos. El índice 0 es el hub, 1..N los destinos y N+1.. las estaciones; así aparecen en las rutas.

## Estructura

```
main.py                 punto de entrada: resuelve una instancia .json
comun/geometria.py      orientación, intersección de segmentos, distancias, envolvente
comun/modelo.py         grafo navegable, pesos vectoriales, regla de recarga y validación
comun/pareto.py         dominancia, archivo, crowding, hipervolumen y diversidad
comun/instancia.py      lectura, escritura y generación de instancias
comun/dibujo.py         mapas con Matplotlib
exact_bb/bb.py          ramificación y poda
geo_heuristic/geo.py    heurística geométrica
metaheuristic/sa.py     recocido simulado
tests/test_drones.py    juego de pruebas
generar_instancias.py   instancias con semilla fija
conteo.py               validación del análisis contando operaciones
experimentos.py         mediciones
graficas.py             métricas, tablas y gráficas
convergencia.py         convergencia del recocido (instancia de 15 destinos)
temperatura.py          prueba de la temperatura inicial del recocido
instancias/             dataset (.json)
resultados/             CSV, tablas, frentes y gráficas generados
```

## Metodología resumida

- Instancias en un mapa de 20 × 20 km con 4 zonas no-fly, 4 estaciones y el hub en el centro. Semilla 2026 + N.
- Riesgo de un segmento: 1 / (1 + d), con d la distancia mínima a la zona no-fly más cercana (el criterio de clase).
- Consumo: 3 % de batería por km, corregido por el viento (±25 %), así que ir y volver no cuesta lo mismo y el grafo es dirigido.
- Tiempo de CPU con `time.process_time()`, media de 5 réplicas. Memoria pico con `tracemalloc` en una ejecución aparte.
- Hipervolumen en el espacio normalizado con el ideal y el nadir de la unión de todos los frentes de cada instancia, punto de referencia (1,1; 1,1; 1,1).
