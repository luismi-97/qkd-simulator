"""
Amplificación de privacidad: comprime la clave reconciliada para eliminar
la información que Eve pudo haber obtenido, ya sea por su ataque directo sobre el canal
cuántico o por los bits de paridad revelados durante error_correction.

Técnica: hashing universal mediante una matriz de Toeplitz aleatoria sobre GF(2),
Una familia de hash de Toepliz es una familia de hash 2-universal, lo que permite aplicar
el lema de extracción de privacidad: si Eve tiene como mucho 'leak_bits' de información
sobre una clave de longitud 'n', comprimirla a 'n-leak_bits-s' bits ('s' un margen de seguridad)
produce una clave final estadísticamente indistiguible aleatoria para Eve.

Estimación de la información filtrada (simplificada para este simulador, no es una cota
de seguridad probada rigurosamente):
    
    leaked_total = bits_leaked_error_correction + n * h2(QBER) + margin

donde h2 es la entropía binaria de Shannon. El término 'n*h2(QBER)' es la estimación 
heurística estándar (usada en muchas implementaciones de BB84) de cuánta información
individual puede haber obtenido un espía dado el QBER observado; 'margin' es un parámetro
de seguridad extra configurable. 
"""

import math, random
from dataclasses import dataclass
from typing import List

import numpy as np
from scipy.linalg import toeplitz

def binary_entropy(p):
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -p * math.log2(p) - (1-p) * math.log2(1-p)

def estimate_final_length(n: int, qber: float, bits_leaked_ec: int, security_margin: int=32):
    # Calcula cuantos bits de la clave final quedan tras descontar toda la información estimada que Eve pudo escuchar
    leaked_qber = n * binary_entropy(qber)
    total_leaked = bits_leaked_ec + leaked_qber + security_margin
    final_length = math.floor(n - total_leaked)
    return max(0, final_length)

def toeplitz_hash(key: List[int], output_length: int, seed: int=None):
    """
    Comprimimos la clave mediante multiplicación por una matriz de Toeplitz aleatoria (m x n)
    en GF(2): salida = T @ key (mod 2).

    Una matriz de Toeplitz queda definida por su primera columna y su primera fila
    (T[i,j] = c[i-j] si i>=j, r[j-i] si j>i), así solo hacen falta (m+n-1) bits aleatorios
    para generarla entera -- mucho más barato que guardar una matriz densa de m*n bits,
    y sigue siendo 2-universal.
    """
    n = len(key)
    if output_length <= 0:
        return []
    if output_length > n:
        raise ValueError("output_length no puede ser mayor que la longitud de la clave")
    
    rng = random.Random(seed)
    first_col = [rng.randint(0, 1) for i in range(output_length)]
    first_row = [rng.randint(0, 1) for i in range(n)]
    first_row[0] = first_col[0] # la esquina debe coincidir

    T = toeplitz(first_col, first_row)
    key_arr = np.array(key, dtype=np.int64)
    output = (T @ key_arr) % 2
    return output.tolist()

@dataclass
class PrivacyAmplificationResult:
    initial_length: int
    final_length: int
    compression_ratio: float
    final_key: List[int]

def amplify(corrected_key: List[int], qber: float, bits_leaked_ec: int, security_margin: int=32, seed: int=None):
    """
    Estima cuanta información filtró Eve y 
    comprime la clave corregida con hashing de Toeplitz.
    """
    n = len(corrected_key)
    final_length = estimate_final_length(n, qber, bits_leaked_ec, security_margin)

    if final_length <= 0:
        return PrivacyAmplificationResult(initial_length=n, final_length=0, compression_ratio=0.0, final_key=[])
    
    final_key = toeplitz_hash(corrected_key, final_length, seed=seed)
    return PrivacyAmplificationResult(initial_length=n, final_length=final_length, compression_ratio=final_length / n if n > 0 else 0.0, final_key=final_key)
