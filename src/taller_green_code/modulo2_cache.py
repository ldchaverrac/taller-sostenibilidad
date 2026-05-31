# ==============================
# MODULO 2: Cache, memoizacion y computacion lazy
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada funcion.
# Las versiones contaminantes estan como referencia.

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================================
# VERSION CONTAMINANTE — O(2^n)
# ============================================================

def fib_contaminante(n: int) -> int:
    if n <= 1:
        return n
    return fib_contaminante(n - 1) + fib_contaminante(n - 2)

# ============================================================
# TAREA 1: fib_memo(n) — memoizacion manual con dict, sin lru_cache
# TAREA 2: fib_iterativo(n) — O(n) tiempo, O(1) espacio
# TAREA 3: fib_matrix(n) — O(log n) con exponenciacion de matrices 2x2
# ============================================================


def fib_memo(n: int, _memo: dict = None) -> int:
    if _memo is None:
        _memo = {}
    if n <= 1:
        return n
    if n in _memo:
        return _memo[n]
    _memo[n] = fib_memo(n - 1, _memo) + fib_memo(n - 2, _memo)
    return _memo[n]


def fib_iterativo(n: int) -> int:
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b


def _mat_mult(A, B):
    a, b, c, d = A
    e, f, g, h = B
    return (a * e + b * g, a * f + b * h,
            c * e + d * g, c * f + d * h)


def fib_matrix(n: int) -> int:
    if n <= 1:
        return n
    # [[1,1],[1,0]]^n -> esquina superior izquierda = fib(n+1)
    resultado = (1, 0, 0, 1)   # identidad
    base = (1, 1, 1, 0)
    exp = n
    while exp > 0:
        if exp & 1:
            resultado = _mat_mult(resultado, base)
        base = _mat_mult(base, base)
        exp >>= 1
    # resultado = M^n; M^n[0][1] = fib(n)
    return resultado[1]


# ============================================================
# VERSION CONTAMINANTE — recalcula cada score sin cache
# ============================================================

def calcular_sin_cache(user_id: str) -> float:
    import random
    return random.random() * 100

# ============================================================
# TAREA: LRUCache desde cero
# ============================================================
# Requisitos:
# - get(key) -> valor o None, O(1)
# - set(key, value) -> None, O(1)
# - evict al insertar cuando capacity alcanzada
# - thread-safe (usa threading.Lock)
# - metodo stats() -> {'hits': int, 'misses': int, 'hit_rate': float}
#
# PISTA: usa un dict + lista doblemente enlazada


class _Nodo:
    __slots__ = ('key', 'value', 'prev', 'next')

    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self._map: dict = {}
        self._hits = 0
        self._misses = 0
        self._lock = threading.Lock()
        # Centinelas para evitar casos borde en el enlazado.
        self._head = _Nodo()   # mas reciente justo despues de head
        self._tail = _Nodo()   # menos reciente justo antes de tail
        self._head.next = self._tail
        self._tail.prev = self._head

    def _remove(self, nodo: _Nodo) -> None:
        nodo.prev.next = nodo.next
        nodo.next.prev = nodo.prev

    def _push_front(self, nodo: _Nodo) -> None:
        nodo.prev = self._head
        nodo.next = self._head.next
        self._head.next.prev = nodo
        self._head.next = nodo

    def get(self, key):
        with self._lock:
            nodo = self._map.get(key)
            if nodo is None:
                self._misses += 1
                return None
            self._hits += 1
            self._remove(nodo)
            self._push_front(nodo)
            return nodo.value

    def set(self, key, value):
        with self._lock:
            if self.capacity <= 0:
                return
            nodo = self._map.get(key)
            if nodo is not None:
                nodo.value = value
                self._remove(nodo)
                self._push_front(nodo)
                return
            if len(self._map) >= self.capacity:
                lru = self._tail.prev
                self._remove(lru)
                del self._map[lru.key]
            nodo = _Nodo(key, value)
            self._map[key] = nodo
            self._push_front(nodo)

    def stats(self) -> dict:
        with self._lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total > 0 else 0.0
            return {'hits': self._hits, 'misses': self._misses, 'hit_rate': hit_rate}


# ============================================================
# VERSION CONTAMINANTE — carga todos los usuarios en RAM
# ============================================================

import random as _random


def _cargar_usuario(uid):
    return {'id': uid, 'activo': _random.random() > 0.05, 'score_base': _random.random()}


def _calcular_score(u):
    return u['score_base'] * (1 + _random.random())


def pipeline_contaminante(user_ids: list) -> list:
    usuarios = [_cargar_usuario(uid) for uid in user_ids]
    activos = [u for u in usuarios if u['activo']]
    scores = [_calcular_score(u) for u in activos]
    top = sorted(scores, reverse=True)[:100]
    return top

# ============================================================
# TAREA: pipeline_verde(user_ids) usando generadores
# ============================================================
# Nunca debe tener mas de ~200 usuarios en memoria simultaneamente
# Retorna el top-100 de scores (lista de floats)


def pipeline_verde(user_ids):
    import heapq

    # Generadores encadenados: nada se materializa hasta consumirse.
    usuarios = (_cargar_usuario(uid) for uid in user_ids)
    activos = (u for u in usuarios if u['activo'])
    scores = (_calcular_score(u) for u in activos)
    # nlargest mantiene a lo sumo 100 elementos en memoria.
    return heapq.nlargest(100, scores)


# ============================================================
# TAREA BONUS: pipeline_paralelo(user_ids, workers=4)
# ============================================================
# Usa concurrent.futures para procesar en paralelo
# Retorna el top-100 de scores


def pipeline_paralelo(user_ids, workers=4):
    import heapq

    def _procesar(uid):
        u = _cargar_usuario(uid)
        if not u['activo']:
            return None
        return _calcular_score(u)

    scores = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for resultado in executor.map(_procesar, user_ids):
            if resultado is not None:
                scores.append(resultado)
    return heapq.nlargest(100, scores)
