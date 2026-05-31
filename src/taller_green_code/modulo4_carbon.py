# ==============================
# MODULO 4: Carbon awareness y time/demand shifting
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada clase/funcion.
# Las versiones contaminantes estan como referencia.

from dataclasses import dataclass
from typing import Callable
import time
import math


@dataclass
class Job:
    id: str
    duracion_horas: float
    deadline: int
    puede_pausar: bool
    prioridad: int           # 1=critico, 2=normal, 3=diferible


@dataclass
class VentanaCarbon:
    hora: int                # 0-23
    intensidad: float        # gCO2/kWh


# ============================================================
# VERSION CONTAMINANTE — asigna todos los jobs a la hora actual
# ============================================================

class NaiveScheduler:
    def schedule(self, jobs: list[Job], ventanas: list[VentanaCarbon]) -> dict:
        return {j.id: 0 for j in jobs}

# ============================================================
# TAREA: CarbonScheduler
# ============================================================
# Scheduler que minimiza SCI de la cola de jobs.
#
# Algoritmo requerido:
# 1. Clasifica ventanas de 24h en: verde (<100), amarilla (100-250), roja (>250)
# 2. Asigna jobs diferibles (prioridad >= 2) a ventanas verdes usando greedy
# 3. Jobs criticos (prioridad = 1) se asignan a la primera hora disponible
# 4. Calcula SCI_total = suma(E_job * I_ventana) / total_requests_procesados
#
# Metodos:
# - schedule(jobs, ventanas) -> dict[str, int]  (job_id -> hora_inicio)
# - sci_estimado(schedule, jobs, ventanas) -> float
# - carbon_evitado_vs_naive(schedule, jobs, ventanas) -> float  (gCO2)
#
# PISTA: ordena las ventanas por intensidad ascendente.
# Para cada job diferible, busca la ventana verde con menor intensidad.


class CarbonScheduler:
    VERDE_MAX = 100.0
    AMARILLO_MAX = 250.0

    @staticmethod
    def _intensidad_por_hora(ventanas: list[VentanaCarbon]) -> dict:
        return {v.hora: v.intensidad for v in ventanas}

    @staticmethod
    def _seleccionar(candidatas: list[VentanaCarbon], usadas: set, deadline: int) -> int:
        # 1) libre y dentro del deadline
        for v in candidatas:
            if v.hora <= deadline and v.hora not in usadas:
                return v.hora
        # 2) libre aunque exceda el deadline
        for v in candidatas:
            if v.hora not in usadas:
                return v.hora
        # 3) la de mayor preferencia (se permite solapamiento como ultimo recurso)
        return candidatas[0].hora if candidatas else 0

    def schedule(self, jobs: list[Job], ventanas: list[VentanaCarbon]) -> dict:
        if not ventanas:
            return {j.id: 0 for j in jobs}

        por_intensidad = sorted(ventanas, key=lambda v: v.intensidad)
        por_hora = sorted(ventanas, key=lambda v: v.hora)

        asignaciones: dict = {}
        usadas: set = set()

        # Criticos (prioridad 1): primera hora disponible.
        for job in jobs:
            if job.prioridad == 1:
                h = self._seleccionar(por_hora, usadas, job.deadline)
                asignaciones[job.id] = h
                usadas.add(h)

        # Diferibles (prioridad >= 2): ventana mas verde (menor intensidad).
        for job in jobs:
            if job.prioridad >= 2:
                h = self._seleccionar(por_intensidad, usadas, job.deadline)
                asignaciones[job.id] = h
                usadas.add(h)

        return asignaciones

    def sci_estimado(self, schedule: dict, jobs: list[Job], ventanas: list[VentanaCarbon]) -> float:
        intensidad = self._intensidad_por_hora(ventanas)
        if not jobs:
            return 0.0
        total_emisiones = 0.0
        for job in jobs:
            hora = schedule.get(job.id, 0)
            i = intensidad.get(hora, ventanas[0].intensidad if ventanas else 0.0)
            # E = duracion_horas (asume 1 kW de carga) -> kWh ; E * I = gCO2
            total_emisiones += job.duracion_horas * i
        # Unidad funcional: numero de jobs procesados.
        return total_emisiones / len(jobs)

    def carbon_evitado_vs_naive(self, schedule: dict, jobs: list[Job], ventanas: list[VentanaCarbon]) -> float:
        intensidad = self._intensidad_por_hora(ventanas)
        naive = NaiveScheduler().schedule(jobs, ventanas)
        carbon_verde = 0.0
        carbon_naive = 0.0
        fallback = ventanas[0].intensidad if ventanas else 0.0
        for job in jobs:
            h_v = schedule.get(job.id, 0)
            h_n = naive.get(job.id, 0)
            carbon_verde += job.duracion_horas * intensidad.get(h_v, fallback)
            carbon_naive += job.duracion_horas * intensidad.get(h_n, fallback)
        return carbon_naive - carbon_verde


# ============================================================
# VERSION CONTAMINANTE — llama a la API cada vez
# ============================================================

class NaivePredictor:
    def predict(self, horizon_hours: int) -> list[float]:
        return [300.0] * horizon_hours

# ============================================================
# TAREA: CarbonPredictor
# ============================================================
# Predice intensidad de carbono para las proximas N horas
# usando datos historicos (serie temporal de 30 dias).
#
# Requisitos:
# - fit(historical: list[tuple[int,float]]) -> None
#   entrena con (unix_timestamp, gCO2_kWh)
# - predict(horizon_hours: int) -> list[float]
#   usa promedio movil ponderado + patron diario (24h seasonality)
# - cache: cada prediccion valida por 30min evita recalculo
# - error_mae() -> float  (mean absolute error sobre holdout set)
#
# PISTA: calcula el promedio de intensidad para cada hora del dia (0-23)
# usando los datos historicos. Combina ese patron diario (70%)
# con un promedio movil reciente (30%) para suavizar.


class CarbonPredictor:
    CACHE_TTL = 1800  # 30 min

    def __init__(self):
        self.historical: list[tuple[int, float]] = []
        self.daily: dict[int, float] = {}
        self.global_mean = 0.0
        self.recent_avg = 0.0
        self.last_hour = 0
        self._cache: dict = {}
        self._cache_time = 0.0

    def fit(self, historical: list[tuple[int, float]]) -> None:
        self.historical = sorted(historical, key=lambda x: x[0])
        if not self.historical:
            return
        # Patron diario: media de intensidad por hora del dia (0-23).
        sumas: dict[int, float] = {}
        conteos: dict[int, int] = {}
        total = 0.0
        for ts, val in self.historical:
            hod = (ts // 3600) % 24
            sumas[hod] = sumas.get(hod, 0.0) + val
            conteos[hod] = conteos.get(hod, 0) + 1
            total += val
        self.daily = {h: sumas[h] / conteos[h] for h in sumas}
        self.global_mean = total / len(self.historical)
        # Promedio movil reciente: ultimas 24 lecturas.
        recientes = [v for _, v in self.historical[-24:]]
        self.recent_avg = sum(recientes) / len(recientes)
        self.last_hour = self.historical[-1][0] // 3600
        self._cache = {}

    def predict(self, horizon_hours: int) -> list[float]:
        ahora = time.time()
        if horizon_hours in self._cache and (ahora - self._cache_time) < self.CACHE_TTL:
            return self._cache[horizon_hours]

        preds: list[float] = []
        for i in range(1, horizon_hours + 1):
            hod = (self.last_hour + i) % 24
            patron = self.daily.get(hod, self.global_mean)
            # 70% patron diario estacional + 30% promedio movil reciente.
            preds.append(0.7 * patron + 0.3 * self.recent_avg)

        self._cache[horizon_hours] = preds
        self._cache_time = ahora
        return preds

    def error_mae(self) -> float:
        if not self.historical:
            return 0.0
        errores = []
        for ts, val in self.historical:
            hod = (ts // 3600) % 24
            pred = self.daily.get(hod, self.global_mean)
            errores.append(abs(pred - val))
        return sum(errores) / len(errores)


# ============================================================
# VERSION CONTAMINANTE — ejecuta sin importar intensidad
# ============================================================

class NoBreaker:
    def check_and_act(self, intensidad: float, job: Job) -> tuple[bool, str]:
        return (True, "sin control")

# ============================================================
# TAREA: EnergyCircuitBreaker
# ============================================================
# Patron Circuit Breaker aplicado a consumo energetico.
#
# Estados: VERDE -> AMARILLO -> ROJO -> VERDE (tras cooldown)
#
# En estado ROJO:
# - Rechaza jobs de prioridad 3
# - Jobs aceptados corren con degradacion
# - Loguea gCO2 evitado por cada accion
#
# Implementa:
# - check_and_act(intensidad: float, job: Job) -> tuple[bool, str]
#   retorna (puede_ejecutar, motivo)
# - get_state() -> str
# - reset() -> None
# - carbon_saved_log() -> list[dict]
#
# Umbrales:
#   UMBRAL_AMARILLO = 150.0 gCO2/kWh
#   UMBRAL_ROJO = 280.0 gCO2/kWh
#   COOLDOWN = 1800 segundos


class EnergyCircuitBreaker:
    UMBRAL_AMARILLO = 150.0
    UMBRAL_ROJO = 280.0
    COOLDOWN_SEGUNDOS = 1800

    def __init__(self):
        self._state = "VERDE"
        self._log: list[dict] = []
        self._entro_rojo: float | None = None

    def _clasificar(self, intensidad: float) -> str:
        if intensidad >= self.UMBRAL_ROJO:
            return "ROJO"
        if intensidad >= self.UMBRAL_AMARILLO:
            return "AMARILLO"
        return "VERDE"

    def check_and_act(self, intensidad: float, job: Job) -> tuple[bool, str]:
        ahora = time.monotonic()
        base = self._clasificar(intensidad)

        if base == "ROJO":
            self._state = "ROJO"
            self._entro_rojo = ahora
        elif self._entro_rojo is not None and (ahora - self._entro_rojo) < self.COOLDOWN_SEGUNDOS:
            # Aun en periodo de enfriamiento tras un evento rojo.
            self._state = "ROJO"
        else:
            self._state = base
            self._entro_rojo = None

        if self._state == "ROJO":
            carbon = job.duracion_horas * intensidad  # gCO2 que se evitan/ahorran
            if job.prioridad == 3:
                self._log.append({
                    'job_id': job.id,
                    'accion': 'rechazado',
                    'intensidad': intensidad,
                    'carbon_saved_g': carbon,
                })
                return (False, "ROJO: job diferible rechazado para evitar emisiones")
            # Jobs criticos/normales corren con degradacion.
            self._log.append({
                'job_id': job.id,
                'accion': 'degradado',
                'intensidad': intensidad,
                'carbon_saved_g': carbon * 0.3,
            })
            return (True, "ROJO: ejecucion degradada")

        if self._state == "AMARILLO":
            return (True, "AMARILLO: ejecucion con precaucion")

        return (True, "VERDE: ejecucion normal")

    def get_state(self) -> str:
        return self._state

    def reset(self) -> None:
        self._state = "VERDE"
        self._entro_rojo = None

    def carbon_saved_log(self) -> list[dict]:
        return self._log
