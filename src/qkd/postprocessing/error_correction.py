"""
Reconciliación de la clave preparada de Alice y Bob mediante una versión simplificada del protocolo Cascade.

Completamente independiente del protocolo QKD usado: solo opera sobre 'sifted_alice_key' / 'sifted_bob_key'
que los protocolos producen todos con la misma forma.

Fases:
    1. 'estimate_qber': Alice y Bob sacrifican una muestra aleatoria de la clave para estimar el QBER
    real. Esos bits se descartan de la clave.
    2. 'reconcile': sobre la clave restante, se divide en bloques y se compara la paridad
    de cada bloque entre Alice y Bob. Si difiere, se hace una búsqueda binaria
    dentro del bloque para localizar y corregir exactamente un bit erróneo --
    funciona bien con un número impar de errores; con un número par la paridad coincide y el error
    pasa desapercibido en esa pasada. Se repiten varias pasadas, con reordenamiento aleatorio de posiciones.
    3. El tamaño del bloque de la primera pasada sigue la heurística clásica de Cascade:
    k1 = round(0.73/QBER). Las primeras 'doubling_passes' pasadas siguientes doblan el tamaño del bloque y
    después se mantiene fijo. Doblarlo en todas las pasadas (doubling_passes=None) hace que los bloques
    acaben siendo tan grandes que, cuando quedan pocos errores, casi siempre contienen un número par de ellos
    y no se detectan: ~40 % de los runs terminaban con errores residuales. Con 2 doblados ese porcentaje
    baja a ~5 % (QBER 3 %) a costa de revelar algo más de paridad.
Cada consulta de paridad revela un bit de información posible del espía. 'bits_leaked' cuenta
cuántos bits de paridad se han revelado en total -- esta cifra es la que alimentará
a Privacy Amplification para decidir cuánto hay que comprimir la clave final.
"""

import random
from dataclasses import dataclass, field
from typing import List, Optional

def xor_parity(key: List[int], positions: List[int]):
    parity = 0
    for p in positions:
        parity ^= key[p]
    return parity

def estimate_qber(alice_key: List[int], bob_key: List[int], sample_fraction: float = 0.1, rng: random.Random = None):
    """
    Sacrificamos una muestra aleatoria de la clave para estimar el QBER real y devuelve
    (qber_estimado, clave_alice_restante, clave_bob_restante) -- los bits usados en la primera muestra
    se eliminan de ambas claves, porque al compararse en abierto dejan de ser secretos.
    """
    rng = rng or random.Random()
    n = len(alice_key)
    if n == 0:
        return 0.0, [], []
    
    sample_size = max(1, round(sample_fraction * n))
    sample_size = min(sample_size, n)
    sample_indices = set(rng.sample(range(n), sample_size))

    mismatches = sum(1 for i in sample_indices if alice_key[i] != bob_key[i])
    qber_estimate = mismatches / sample_size

    remaining = [i for i in range(n) if i not in sample_indices]
    remaining_alice = [alice_key[i] for i in remaining]
    remaining_bob = [bob_key[i] for i in remaining]
    return qber_estimate, remaining_alice, remaining_bob

def run_pass(alice_key: List[int], bob_key: List[int], block_size: int, rng: random.Random):
    # Una pasada de Cascade -> bloques + búsqueda binaria. Corrige bob_key in-place
    n = len(alice_key)
    if n == 0 or block_size < 1:
        return 0,0
    
    order = list(range(n))
    rng.shuffle(order)

    leaked = 0
    corrected = 0
    for start in range(0, n, block_size):
        block = order[start: start + block_size]
        leaked += 1
        if xor_parity(alice_key, block) == xor_parity(bob_key, block):
            continue
        positions = block
        while len(positions) > 1:
            mid = len(positions)//2
            left = positions[:mid]
            leaked += 1
            if xor_parity(alice_key, left) != xor_parity(bob_key, left):
                positions = left
            else:
                positions = positions[mid:]

        pos = positions[0]
        bob_key[pos] ^= 1
        corrected += 1
    return leaked, corrected

@dataclass
class ReconciliationResult:
    qber_estimate: float
    initial_length: int # longitud de la clave original
    final_length: int # longitud tras descartar la muestra de estimación
    bits_leaked: int # bits de paridad revelados
    errors_corrected: int
    remaining_errors: int
    alice_key: List[int] # clave de alice tras descartar la muestra
    corrected_bob_key: List[int] # clave de bob corregida
    
def reconcile(alice_key: List[int], bob_key: List[int], sample_fraction: float=0.1, passes: int=4, seed: int=None, doubling_passes: Optional[int]=2) -> ReconciliationResult:
    rng = random.Random(seed)
    qber_estimate, a_key, b_key = estimate_qber(alice_key, bob_key, sample_fraction, rng)
    n = len(a_key)

    total_leaked = 0
    total_corrected = 0
    if n > 0:
        k = max(1, min(n, round(0.73/qber_estimate))) if qber_estimate > 0 else n
        for i in range(passes):
            leaked, corrected = run_pass(a_key, b_key, k, rng)
            total_leaked += leaked
            total_corrected += corrected 
            if doubling_passes is None or i < doubling_passes:
                k = min(k * 2, n)

    remaining_errors = sum(1 for a, b in zip(a_key, b_key) if a != b)

    return ReconciliationResult(qber_estimate=qber_estimate, initial_length=len(alice_key),
                                final_length=n, bits_leaked=total_leaked, errors_corrected=total_corrected,
                                remaining_errors=remaining_errors, alice_key=a_key, corrected_bob_key=b_key)