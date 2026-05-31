# ==============================
# MODULO 5: Medicion real del SCI
# ==============================
#
# INSTRUCCIONES:
# Implementa el harness de medicion y el benchmark integrado.
# Este modulo orquesta todos los anteriores.

import time
import json
import csv
from typing import Callable


# ============================================================
# CLASE DE APOYO: SCI_Result
# ============================================================

class SCI_Result:
    def __init__(self, funcion: str, emisiones: float, duracion: float,
                 unidad_funcional: int, energia: float, reduccion: float = None):
        self.funcion = funcion
        self.emisiones_kg_co2 = emisiones
        self.duracion_segundos = duracion
        self.unidad_funcional = unidad_funcional
        self.sci = emisiones / unidad_funcional if unidad_funcional > 0 else 0.0
        self.energia_kwh = energia
        self.reduccion_vs_baseline = reduccion

    def to_dict(self) -> dict:
        return {
            'funcion': self.funcion,
            'emisiones_kg_co2': self.emisiones_kg_co2,
            'duracion_segundos': self.duracion_segundos,
            'unidad_funcional': self.unidad_funcional,
            'sci': self.sci,
            'energia_kwh': self.energia_kwh,
            'reduccion_vs_baseline': self.reduccion_vs_baseline,
        }


class CompareResult:
    def __init__(self, verde: SCI_Result, contaminante: SCI_Result):
        self.verde = verde
        self.contaminante = contaminante
        self.reduccion_pct = (
            ((contaminante.sci - verde.sci) / contaminante.sci * 100)
            if contaminante.sci > 0
            else 0.0
        )


# ============================================================
# TAREA: SCI_Harness
# ============================================================
# Instrumenta cualquier funcion y calcula su contribucion al SCI.
#
# Requisitos:
# - measure(fn: Callable, args: tuple, functional_unit: int) -> SCI_Result
#   Mide tiempo de ejecucion y estima emisiones basado en CPU time.
#   Formula: emisiones_kg = duracion_segundos * 0.00003 * 400.0
#
# - compare(fn_verde, fn_contaminante, args, fu) -> CompareResult
#   retorna la comparacion con reduccion porcentual de SCI
#
# - export_csv(resultados: list, path: str) -> None
#   exporta los resultados a un archivo CSV con headers correctos
#
# PISTA: usa time.perf_counter() para medir con precision.
# La constante 0.00003 representa kWh por segundo de CPU (~108W).
# La constante 400.0 es la intensidad de carbono promedio (gCO2/kWh).


class SCI_Harness:
    # kWh por segundo de CPU (~108W) y gCO2/kWh promedio de la red.
    KWH_POR_SEGUNDO = 0.00003
    INTENSIDAD_CARBONO = 400.0

    def measure(self, fn: Callable, args: tuple, functional_unit: int,
                name: str = None) -> SCI_Result:
        inicio = time.perf_counter()
        fn(*args)
        duracion = time.perf_counter() - inicio

        energia_kwh = duracion * self.KWH_POR_SEGUNDO
        emisiones_kg = energia_kwh * self.INTENSIDAD_CARBONO
        nombre = name or getattr(fn, '__name__', 'anonima')

        return SCI_Result(
            funcion=nombre,
            emisiones=emisiones_kg,
            duracion=duracion,
            unidad_funcional=functional_unit,
            energia=energia_kwh,
        )

    def compare(self, fn_verde: Callable, fn_contaminante: Callable,
                args: tuple, fu: int) -> CompareResult:
        verde = self.measure(fn_verde, args, fu)
        contaminante = self.measure(fn_contaminante, args, fu)
        return CompareResult(verde, contaminante)

    def export_csv(self, resultados: list, path: str) -> None:
        if not resultados:
            return
        filas = [r.to_dict() for r in resultados]
        campos = list(filas[0].keys())
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=campos)
            writer.writeheader()
            for fila in filas:
                writer.writerow(fila)


# ============================================================
# TAREA: ejecutar_benchmark_completo()
# ============================================================
# Ejecuta todos los algoritmos de modulos 1-4 instrumentados
# y genera el SCI final del taller.
#
# Retorna un dict con:
# {
#   'sci_total': float,         # SCI promedio de todas las implementaciones verdes
#   'resultados': list[dict],    # Lista de resultados individuales
# }
#
# Debes importar y ejecutar:
# - buscar_log_verde (con datos de prueba)
# - dedup_verde
# - top_k_verde
# - fib_iterativo
# - LRUCache (test de hits/misses)
# - BloomFilter (test de insercion/consulta)
# - procesar_csv_verde (crea un CSV temporal de prueba)
# - CarbonScheduler.schedule
#
# PISTA: crea datos sinteticos pequenos para cada benchmark
# (ej. 10000 logs en vez de 10M). El SCI_Harness se encarga
# de estimar las emisiones proporcionalmente.


def ejecutar_benchmark_completo() -> dict:
    import os
    import tempfile

    from taller_green_code.modulo1_algoritmos import (
        buscar_log_verde, dedup_verde, top_k_verde,
    )
    from taller_green_code.modulo2_cache import fib_iterativo, LRUCache
    from taller_green_code.modulo3_estructuras import BloomFilter, procesar_csv_verde
    from taller_green_code.modulo4_carbon import CarbonScheduler, Job, VentanaCarbon

    harness = SCI_Harness()

    # --- Datos sinteticos pequenos (escalados respecto a produccion) ---
    logs_ord = sorted(
        [{'id': str(i), 'ts': i, 'severity': i % 100} for i in range(10000)],
        key=lambda x: x['ts'],
    )
    logs_dup = [{'id': str(i % 500), 'ts': i} for i in range(10000)]
    logs_topk = [{'id': str(i), 'severity': i % 1000} for i in range(10000)]

    def bench_busqueda():
        for ts in range(10000):
            buscar_log_verde(logs_ord, ts)

    def bench_dedup():
        dedup_verde(logs_dup)

    def bench_topk():
        top_k_verde(logs_topk, 10)

    def bench_fib():
        fib_iterativo(100000)

    def bench_lru():
        cache = LRUCache(1000)
        for i in range(10000):
            cache.set(str(i), i)
        for i in range(10000):
            cache.get(str(i % 1500))

    def bench_bloom():
        bf = BloomFilter(10000, 0.01)
        for i in range(10000):
            bf.add(f"event_{i}")
        for i in range(10000):
            _ = f"event_{i}" in bf

    csv_path = os.path.join(tempfile.gettempdir(), "benchmark_sci_temp.csv")
    with open(csv_path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'latency_ms', 'status'])
        for i in range(50000):
            w.writerow([i, 50 + (i % 20), 200])

    def bench_csv():
        procesar_csv_verde(csv_path)

    jobs = [
        Job(id=f"j{i}", duracion_horas=1.0, deadline=23,
            puede_pausar=True, prioridad=(i % 3) + 1)
        for i in range(100)
    ]
    ventanas = [VentanaCarbon(hora=h, intensidad=50 + h * 10) for h in range(24)]

    def bench_scheduler():
        CarbonScheduler().schedule(jobs, ventanas)

    mediciones = [
        harness.measure(bench_busqueda, (), 10000, name="buscar_log_verde"),
        harness.measure(bench_dedup, (), 10000, name="dedup_verde"),
        harness.measure(bench_topk, (), 10000, name="top_k_verde"),
        harness.measure(bench_fib, (), 1, name="fib_iterativo"),
        harness.measure(bench_lru, (), 20000, name="LRUCache"),
        harness.measure(bench_bloom, (), 20000, name="BloomFilter"),
        harness.measure(bench_csv, (), 50000, name="procesar_csv_verde"),
        harness.measure(bench_scheduler, (), 100, name="CarbonScheduler"),
    ]

    try:
        os.remove(csv_path)
    except OSError:
        pass

    resultados = [r.to_dict() for r in mediciones]
    sci_total = sum(r.sci for r in mediciones) / len(mediciones)

    return {
        'sci_total': sci_total,
        'resultados': resultados,
    }


# ============================================================
# CONFIGURACION DE REFERENCIA (no modificar)
# ============================================================

BENCHMARK_CONFIG = {
    "m1_busqueda":      {"n": 1_000_000, "fu": 10_000},
    "m1_dedup":         {"n": 500_000,   "fu": 500_000},
    "m1_topk":          {"n": 1_000_000, "fu": 1_000_000, "k": 10},
    "m2_pipeline":      {"n": 1_000_000, "fu": 1_000_000},
    "m2_lru":           {"ops": 100_000, "fu": 100_000},
    "m3_bloom":         {"n": 1_000_000, "fu": 1_000_000},
    "m3_csv":           {"filas": 5_000_000, "fu": 5_000_000},
    "m4_scheduler":     {"jobs": 100,    "fu": 100},
}
