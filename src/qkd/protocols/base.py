"""
Interfaz común para todos los protocolos QKD. 
BB84, B92 y E91 heredarán de esta clase e implementarán una simulación.

El resultado de una simulacion siempre es un objeto RunResult, para que podamos usar 
el análisis estadístico tratando a los tres por igual.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class RunResult:
    """
    Resultado de una simulación de un protocolo QKD
    """
    n_qubits: int
    alice_bits: List[int]
    alice_bases: List[int]
    bob_bits: List[int]
    bob_bases: List[int]
    sifted_alice_key: List[int] = field(default_factory=list)
    sifted_bob_key: List[int] = field(default_factory=list)
    qber: Optional[float] = None # Quantum error rate
    sifted_length: int = 0
    intercepted_mask: Optional[List[bool]] = None # True en las posiciones que Eve intervino
    chsh_s: Optional[float] = None # Parámetro S del test chsh (para E91)

    def compute_sifting(self):
        """
        Nos quedamos solo con las posiciones de Alice y Bob 
        que coincidieron de Base
        """
        indices = [i for i in range(self.n_qubits) if self.alice_bases[i] == self.bob_bases[i]]
        self.finalize(indices)

    def finalize(self, sifted_indices: List[int]):
        """
        Dado un conjunto de ídices ya decidido por el prtocolo, calcula 
        la clave tamizada y el QBER a partir de ellos.
        """
        a_key = [self.alice_bits[i] for i in sifted_indices]
        b_key = [self.bob_bits[i] for i in sifted_indices]
        self.sifted_alice_key = a_key
        self.sifted_bob_key = b_key
        self.sifted_length = len(a_key)
        if self.sifted_length > 0:
            errors = sum(1 for a, b in zip(a_key, b_key) if a != b)
            self.qber = errors / self.sifted_length
        else:
            self.qber = None


class Protocol(ABC):
    """
    Interfaz que deben implementar BB84, B92, E91
    """
    name: str = "base"

    def __init__(self, noise_model=None, attack=None):
        """
        noise_model y attack son opcionales:
        cualquier protocolo puede combinarse con cualquier ruido/ataque
        """
        self.noise_model = noise_model
        self.attack = attack

    @abstractmethod
    def run(self, n_qubits:int) -> RunResult:
        """
        Ejecutamos el protocolo para n_qubits y devuelve un RunResult
        """
        raise NotImplementedError

