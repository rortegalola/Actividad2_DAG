PY ?= python3
INST ?= instancias/n10.json
LIMITE ?= 30
NODOS ?= 0

# "make" lo ejecuta todo: pruebas, instancias, conteo, experimentos y graficas.
all: test instancias conteo experimentos graficas convergencia

# Resuelve una instancia .json con los tres algoritmos:
#   make run INST=instancias/n15.json LIMITE=30 NODOS=500000
# (NODOS=0 significa sin limite de nodos, solo el de tiempo)
run:
	$(PY) main.py $(INST) $(LIMITE) 1 $(NODOS)

test:
	$(PY) -m unittest -v tests.test_drones

instancias:
	$(PY) generar_instancias.py instancias

conteo:
	$(PY) conteo.py resultados/conteo.csv

experimentos:
	$(PY) experimentos.py resultados $(LIMITE)

graficas:
	$(PY) graficas.py resultados

convergencia:
	$(PY) convergencia.py instancias/n15.json resultados

# Prueba de la temperatura inicial del recocido (necesita los experimentos).
temperatura:
	$(PY) temperatura.py resultados

.PHONY: all run test instancias conteo experimentos graficas convergencia temperatura
