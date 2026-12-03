"""
Interfaz común para los ataques del espía, Eve.

Modelo Físico: interceptar y reenviar destruye el estado original 
(Eve mide y eso colapsa la superposición), así que no se puede
representar como una instrucción unitaria/Kraus insertada en el circuito 
Alice -> Bob (a diferencia del ruido). Cada ataque se simula en dos fases:

Fase 1 (Alice -> Eve): para los qubits que Eve decide interceptar, 
se construye un circuito Alice-prepara / Eve-mide y se ejecuta  en batch 
para obtener el bit que Eve observa.

Fase 2 (Eve -> Bob): Eve repara el qubit con el bit y la base que ella midió, ese es el que 
sigue viaje (hacia el canal de ruido y la medida de Bob). Esto es lo que
hace bb84 con el resultado de apply().

apply() devuelve siempre: delivered_bits, delivered_bases, intercepted_mask

- delivered_bits/delivered_bases: lo que efectivamente continua hacia Bob
(idéntico a lo de Alice en las posiciones no atacadas).
- intercepted_mask: lista de booleanos, True donde Eve intervino; útil para
Statistical_Analysis: informacion de Eeve, tasa de deteccion, etc.
"""

import random 
from abc import ABC, abstractmethod
from typing import List, Tuple, Dict, Iterable

from qiskit_aer import AerSimulator
from qkd.core.qubit import prepare_qubit, add_measurement
from qkd.core.backend import make_backend

class EveAttack(ABC):
    """
    Interfaz que deben implementar todos los ataques de Eve
    """
    name : str = "base_attack"

    def __init__(self, seed):
        self._rng = random.Random(seed)
        self.backend = make_backend()

    @abstractmethod
    def apply(self, alice_bits: List[int], alice_bases: List[int]) -> Tuple[List[int], List[int], List[bool]]:
        """
        Dado lo que Alice preparó (bit, base) por cada qubit, decide qué posiciones
        intercepta Eve y devuelve lo que efectivamente se reenvía hacia Bob: 
        (delivered_bits, delivered_bases, mask)
        """
        raise NotImplementedError
    
    def resend_batch(self, bits: List[int], bases: List[int], indices: Iterable[int]) -> Tuple[Dict[int, int], Dict[int, int]]:
        """
        Simula, para cada posicion en indices, que Eve intercepta el qubit
        (bits[i], bases[i]): elige una base propia al azar, mide, y ese es el bit/base
        que reenvía. Ejecuta todas las medidas en un único batch por eficiencia.

        Devuelve dos diccionarios {indice : valor} : eve_bits, eve_bases
        """
        indices = list(indices)
        if not indices:
            return {}, {}
        
        eve_bases = {i: self._rng.randint(0, 1) for i in indices}
        circuits = []
        for i in indices:
            qc = prepare_qubit(bits[i], bases[i])
            add_measurement(qc, eve_bases[i])
            circuits.append(qc)

        job = self.backend.run(circuits, shots=1, memory=True, seed_simulator=self._rng.randint(0, 2**31 - 1))
        result = job.result()

        eve_bits = {}
        for pos, i in enumerate(indices):
            eve_bits[i] = int(result.get_memory(pos)[0])

        return eve_bits, eve_bases
    
    def __repr__(self):
        return f"{self.name}()"