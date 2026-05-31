# ==============================
# MODULO 1: Complejidad algoritmica y consumo energetico
# ==============================
#
# INSTRUCCIONES:
# Cada funcion tiene una version "contaminante" que NO debes modificar.
# Implementa la version "verde" debajo de cada una.
# Los tests verificaran que tu implementacion:
#   - Produce el mismo resultado que la version contaminante
#   - Usa menos tiempo de CPU (menor complejidad algoritmica)
#
# PISTA: Antes de escribir codigo, identifica la complejidad de la version
# contaminante y piensa en una estructura de datos/algoritmo que la reduzca.

# ============================================================
# VERSION CONTAMINANTE (referencia, NO modificar)
# ============================================================

# VERSION CONTAMINANTE — O(n) por busqueda
def buscar_log_lineal(logs: list[dict], timestamp: int) -> dict | None:
    for entry in logs:
        if entry['ts'] == timestamp:
            return entry
    return None

# ============================================================
# TU TAREA: implementar buscar_log_verde(logs, timestamp)
# ============================================================
# Requisitos:
#  - O(log n) tiempo
#  - Sin imports de bisect (implementa tu la busqueda binaria)
#  - Maneja lista vacia y timestamp inexistente
#  - Asume que logs esta ordenado por 'ts' ascendentemente
#
# Ejemplo:
#   logs = [{'id':'1','ts':100},{'id':'2','ts':200}]
#   buscar_log_verde(logs, 100) -> {'id':'1','ts':100}


def buscar_log_verde(logs: list[dict], timestamp: int) -> dict | None:
    lo, hi = 0, len(logs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        ts = logs[mid]['ts']
        if ts == timestamp:
            return logs[mid]
        if ts < timestamp:
            lo = mid + 1
        else:
            hi = mid - 1
    return None


# ============================================================
# VERSION CONTAMINANTE — O(n^2)
# ============================================================

def dedup_contaminante(logs: list[dict]) -> list[dict]:
    resultado = []
    for log in logs:
        if log not in resultado:
            resultado.append(log)
    return resultado

# ============================================================
# TU TAREA: dedup_verde(logs) en O(n) tiempo y O(n) espacio
# ============================================================
# El campo unico es log['id'] (str)
# Debes preservar el orden de primera aparicion


def dedup_verde(logs: list[dict]) -> list[dict]:
    vistos = set()
    resultado = []
    for log in logs:
        clave = log['id']
        if clave not in vistos:
            vistos.add(clave)
            resultado.append(log)
    return resultado


# ============================================================
# VERSION CONTAMINANTE — O(n log n)
# ============================================================

def top_k_contaminante(logs: list[dict], k: int) -> list[dict]:
    return sorted(logs, key=lambda x: x['severity'], reverse=True)[:k]

# ============================================================
# TU TAREA: top_k_verde(logs, k) en O(n log k)
# ============================================================
# Usa un heap manual de tamano maximo k (sin heapq, implementalo tu)
# Los elementos deben ordenarse por 'severity' descendente
# Si k >= len(logs), retorna todos ordenados
# Si k <= 0, retorna lista vacia


def _sift_down(heap: list, i: int, size: int) -> None:
    # heap de tuplas (severity, idx, log) ordenado como min-heap por severity
    while True:
        menor = i
        izq, der = 2 * i + 1, 2 * i + 2
        if izq < size and heap[izq][0] < heap[menor][0]:
            menor = izq
        if der < size and heap[der][0] < heap[menor][0]:
            menor = der
        if menor == i:
            return
        heap[i], heap[menor] = heap[menor], heap[i]
        i = menor


def _sift_up(heap: list, i: int) -> None:
    while i > 0:
        padre = (i - 1) // 2
        if heap[i][0] < heap[padre][0]:
            heap[i], heap[padre] = heap[padre], heap[i]
            i = padre
        else:
            return


def top_k_verde(logs: list[dict], k: int) -> list[dict]:
    if k <= 0:
        return []
    if k >= len(logs):
        return sorted(logs, key=lambda x: x['severity'], reverse=True)

    # Min-heap de tamano maximo k: la raiz es el menor de los k mayores.
    heap: list = []
    for idx, log in enumerate(logs):
        sev = log['severity']
        if len(heap) < k:
            heap.append((sev, idx, log))
            _sift_up(heap, len(heap) - 1)
        elif sev > heap[0][0]:
            heap[0] = (sev, idx, log)
            _sift_down(heap, 0, k)

    # Reproduce sorted(..., reverse=True): severidad descendente,
    # y a igualdad de severidad se conserva el orden de aparicion (idx ascendente).
    heap.sort(key=lambda t: (-t[0], t[1]))
    return [t[2] for t in heap]
