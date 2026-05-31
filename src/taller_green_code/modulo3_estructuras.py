# ==============================
# MODULO 3: Estructuras de datos y acceso a disco
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada estructura/algoritmo.
# Las versiones contaminantes estan como referencia.

import math
import hashlib
import csv


# ============================================================
# VERSION CONTAMINANTE — dict plano, 12GB de RAM para 50M URLs
# ============================================================

class DictURLs:
    def __init__(self):
        self.data: dict[str, bool] = {}

    def insert(self, url: str) -> None:
        self.data[url] = True

    def search(self, url: str) -> bool:
        return self.data.get(url, False)

# ============================================================
# TAREA: PatriciaTrie (Trie comprimido)
# ============================================================
# Requisitos:
# - insert(url: str) -> None
# - search(url: str) -> bool   O(m) donde m = len(url)
# - starts_with(prefix: str) -> list[str]  O(m + k)
# - memory_footprint() -> int  (bytes aproximados)
# - El trie comprimido debe usar <=30% de la RAM del dict equivalente
#   para un conjunto de 100k URLs con prefijos comunes
#
# PISTA: en un Trie normal cada caracter es un nodo.
# En un Patricia Trie, comprimes caminos sin bifurcaciones en un solo nodo.


class _Edge:
    __slots__ = ('label', 'child')

    def __init__(self, label: str, child: '_TrieNode'):
        self.label = label
        self.child = child


class _TrieNode:
    __slots__ = ('children', 'is_word')

    def __init__(self):
        self.children: dict[str, _Edge] = {}
        self.is_word = False


def _common_prefix_len(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


class PatriciaTrie:
    def __init__(self):
        self.root = _TrieNode()

    def insert(self, url: str) -> None:
        node = self.root
        i = 0
        while i < len(url):
            c = url[i]
            edge = node.children.get(c)
            if edge is None:
                nuevo = _TrieNode()
                nuevo.is_word = True
                node.children[c] = _Edge(url[i:], nuevo)
                return
            label = edge.label
            cp = _common_prefix_len(label, url[i:])
            if cp == len(label):
                # Etiqueta consumida por completo: descendemos.
                i += cp
                node = edge.child
                continue
            # Hay que partir la arista en el punto de divergencia.
            medio = _TrieNode()
            sufijo = label[cp:]
            medio.children[sufijo[0]] = _Edge(sufijo, edge.child)
            edge.label = label[:cp]
            edge.child = medio
            i += cp
            node = medio
            if i == len(url):
                medio.is_word = True
            else:
                resto = url[i:]
                hoja = _TrieNode()
                hoja.is_word = True
                medio.children[resto[0]] = _Edge(resto, hoja)
            return
        node.is_word = True

    def search(self, url: str) -> bool:
        node = self.root
        i = 0
        while i < len(url):
            edge = node.children.get(url[i])
            if edge is None:
                return False
            label = edge.label
            if url[i:i + len(label)] != label:
                return False
            i += len(label)
            node = edge.child
        return node.is_word

    def _collect(self, node: _TrieNode, base: str, out: list[str]) -> None:
        if node.is_word:
            out.append(base)
        for edge in node.children.values():
            self._collect(edge.child, base + edge.label, out)

    def starts_with(self, prefix: str) -> list[str]:
        if prefix == "":
            return []
        node = self.root
        i = 0
        base = ""
        while i < len(prefix):
            edge = node.children.get(prefix[i])
            if edge is None:
                return []
            label = edge.label
            cp = _common_prefix_len(label, prefix[i:])
            if cp == len(prefix) - i:
                # El prefijo termina dentro (o al final) de esta etiqueta:
                # todo el subarbol bajo la arista comparte el prefijo.
                resultado: list[str] = []
                self._collect(edge.child, base + label, resultado)
                return resultado
            if cp == len(label):
                base += label
                i += cp
                node = edge.child
                continue
            return []
        # prefijo == camino exacto a un nodo
        resultado = []
        self._collect(node, base, resultado)
        return resultado

    def memory_footprint(self) -> int:
        # Estimacion en bytes: por nodo una pequena sobrecarga de objeto,
        # por arista la sobrecarga de la estructura mas los caracteres de la
        # etiqueta (ASCII, 1 byte/char). El ahorro real proviene de compartir
        # prefijos comunes en una sola arista.
        total = 0
        pila = [self.root]
        while pila:
            node = pila.pop()
            total += 16  # nodo + dict de hijos (referencia)
            for edge in node.children.values():
                total += 24 + len(edge.label)
                pila.append(edge.child)
        return total


# ============================================================
# VERSION CONTAMINANTE — set en RAM para 500M eventos
# ============================================================

class SetDedup:
    def __init__(self):
        self.data: set[str] = set()

    def add(self, item: str):
        self.data.add(item)

    def contains(self, item: str) -> bool:
        return item in self.data

# ============================================================
# TAREA: BloomFilter
# ============================================================
# Filtro de Bloom para deduplicacion sin almacenar elementos.
#
# Requisitos:
# - __init__(n: int, fp_rate: float) — calcula automaticamente
#   tamano optimo del bitarray y numero de hash functions
# - add(item: str) -> None
# - __contains__(item: str) -> bool
# - false_positive_rate() -> float  (tasa real medida)
# - El bitarray debe ser un bytearray, NO una lista de bool
# - Para 1M inserciones con fp_rate=0.01: usar <2MB RAM
#
# Formulas:
#   m = -(n * ln(p)) / (ln(2)^2)   # tamano optimo del bitarray
#   k = (m / n) * ln(2)            # hash functions optimas
#
# PISTA: usa double hashing con sha256 + md5 para generar k posiciones


class BloomFilter:
    def __init__(self, n: int, fp_rate: float):
        self.n = n
        self.fp_rate = fp_rate
        # m = -(n * ln p) / (ln 2)^2 ; k = (m / n) * ln 2
        ln2 = math.log(2)
        self.m = max(1, math.ceil(-(n * math.log(fp_rate)) / (ln2 ** 2)))
        self.k = max(1, round((self.m / n) * ln2))
        self.bit_array = bytearray((self.m + 7) // 8)
        self.count = 0

    def _posiciones(self, item: str):
        data = item.encode('utf-8')
        h1 = int.from_bytes(hashlib.sha256(data).digest()[:8], 'big')
        h2 = int.from_bytes(hashlib.md5(data).digest()[:8], 'big')
        if h2 == 0:
            h2 = 1
        for i in range(self.k):
            yield (h1 + i * h2) % self.m

    def add(self, item: str):
        for pos in self._posiciones(item):
            self.bit_array[pos >> 3] |= (1 << (pos & 7))
        self.count += 1

    def __contains__(self, item: str) -> bool:
        for pos in self._posiciones(item):
            if not (self.bit_array[pos >> 3] & (1 << (pos & 7))):
                return False
        return True

    def false_positive_rate(self) -> float:
        # Tasa teorica esperada dado el numero real de inserciones:
        # (1 - e^(-k*count/m))^k
        if self.count == 0:
            return 0.0
        return (1 - math.exp(-self.k * self.count / self.m)) ** self.k


# ============================================================
# VERSION CONTAMINANTE — carga todo el CSV en RAM (8GB)
# ============================================================

def procesar_csv_contaminante(path: str) -> dict:
    with open(path) as f:
        datos = f.readlines()
    valores = []
    for linea in datos[1:]:
        try:
            valores.append(float(linea.split(',')[1]))
        except (ValueError, IndexError):
            pass
    n = len(valores)
    media = sum(valores) / n
    varianza = sum((x - media) ** 2 for x in valores) / n
    valores.sort()
    p95 = valores[int(n * 0.95)]
    p99 = valores[int(n * 0.99)]
    return {
        'count': n,
        'mean': media,
        'std_dev': math.sqrt(varianza),
        'p95': p95,
        'p99': p99,
    }

# ============================================================
# TAREA: procesar_csv_verde(path, chunk_size=50000)
# ============================================================
# Debe calcular: media, desviacion estandar, percentil 95 y 99
# de la columna 'latency_ms' SIN cargar todo en memoria.
#
# PISTAS:
# - Usa el algoritmo de Welford para media/varianza en streaming
# - Para percentiles: implementa reservoir sampling con 1000 muestras
# - Lee el CSV por chunks/filas, nunca tengas mas de chunk_size
#   lineas en memoria
#
# Algoritmo de Welford (una sola pasada):
#   para cada valor x:
#     count += 1
#     delta = x - mean
#     mean += delta / count
#     delta2 = x - mean
#     M2 += delta * delta2
#   varianza = M2 / count


def procesar_csv_verde(path: str, chunk_size: int = 50000, col_idx: int = 0) -> dict:
    import random

    RESERVOIR_SIZE = 1000
    # Welford (media/varianza en una pasada, O(1) memoria).
    count = 0
    mean = 0.0
    M2 = 0.0
    # Reservoir sampling para percentiles (memoria acotada).
    sample: list[float] = []

    with open(path, newline='') as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            return {'count': 0, 'mean': 0.0, 'std_dev': 0.0, 'p95': None, 'p99': None}

        if 'latency_ms' in header:
            idx = header.index('latency_ms')
        else:
            idx = col_idx

        for fila in reader:
            try:
                x = float(fila[idx])
            except (ValueError, IndexError):
                continue
            # Welford
            count += 1
            delta = x - mean
            mean += delta / count
            delta2 = x - mean
            M2 += delta * delta2
            # Reservoir
            if len(sample) < RESERVOIR_SIZE:
                sample.append(x)
            else:
                j = random.randint(0, count - 1)
                if j < RESERVOIR_SIZE:
                    sample[j] = x

    if count == 0:
        return {'count': 0, 'mean': 0.0, 'std_dev': 0.0, 'p95': None, 'p99': None}

    std_dev = math.sqrt(M2 / count)
    sample.sort()
    s = len(sample)
    p95 = sample[min(s - 1, int(s * 0.95))]
    p99 = sample[min(s - 1, int(s * 0.99))]
    return {
        'count': count,
        'mean': mean,
        'std_dev': std_dev,
        'p95': p95,
        'p99': p99,
    }
