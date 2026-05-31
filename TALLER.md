# Taller Green Code — Estado y ejecucion

**Completado: las 55 funciones/clases "verde" estan implementadas y los 55 tests pasan.**

```
55 passed
```

---

## Como correr los tests

El proyecto no tiene dependencias de ejecucion; solo `pytest` para las pruebas.
Si tu Python de sistema bloquea `pip install` (PEP 668, comun en Arch/Debian),
usa un entorno virtual:

```bash
# 1. Crear el entorno virtual e instalar pytest
python -m venv .venv
.venv/bin/pip install pytest

# 2. Ejecutar toda la suite
.venv/bin/python -m pytest -q

# 3. (opcional) Ejecutar un modulo concreto
.venv/bin/python -m pytest tests/test_modulo1.py -v
```

Si tu entorno permite instalar paquetes directamente, basta con:

```bash
pip install pytest
pytest -q
```

La configuracion de `pyproject.toml` ya define `pythonpath = ["src"]`, asi que
los tests encuentran el paquete `taller_green_code` sin instalacion adicional.

---

## Que se implemento (resumen por modulo)

| Modulo | Implementaciones verdes |
|--------|-------------------------|
| 1 | `buscar_log_verde` (busqueda binaria manual O(log n)), `dedup_verde` (tracking con `set`, O(n)), `top_k_verde` (min-heap manual O(n log k)) |
| 2 | `fib_memo` / `fib_iterativo` / `fib_matrix` (exponenciacion de matrices O(log n)), `LRUCache` (lista doblemente enlazada + dict, O(1), thread-safe), `pipeline_verde` y `pipeline_paralelo` (generadores lazy + ThreadPool) |
| 3 | `PatriciaTrie` (trie comprimido con split de aristas), `BloomFilter` (bytearray + double hashing sha256/md5), `procesar_csv_verde` (Welford streaming + reservoir sampling) |
| 4 | `CarbonScheduler` (greedy a ventanas verdes + SCI y carbono evitado), `CarbonPredictor` (patron diario 70% + media movil 30% con cache), `EnergyCircuitBreaker` (estados VERDE/AMARILLO/ROJO con cooldown y log de carbono) |
| 5 | `SCI_Harness` (`measure` / `compare` / `export_csv`) y `ejecutar_benchmark_completo` (instrumenta los modulos 1-4 con datos sinteticos) |
