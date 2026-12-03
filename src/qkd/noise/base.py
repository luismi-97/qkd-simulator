"""
Interfaz para los modelos de ruido.
Cada subclase construye un canal cuántico y lo muestra como una instrucción 
que se puede introducir directamente en el circuito del qubit viajero.

Importante: los canales de ruido implican operadores de Kraus (estado mixto),
por lo que el backend debe simularse con AerSimulator, method="density_matrix", en vez
del método "statevector" (solo aguanta evolución unitaria pura).
"""

from abc import ABC, abstractmethod
from qiskit import QuantumCircuit

class NoiseModel(ABC):
    """
    Interfaz que implementan todos los canales de ruido
    """

    name: str = "base_noise"

    def __init__(self, p : float):
        """
        p -> parámetro de intensidad de ruido [0, 1]
        """
        if not (0.0 <= p <= 1.0):
            raise ValueError(f"El parámetro de ruido debe estar en [0,1], recibido {p}")
        self.p = p
        self.error = self.build_error()
        self.instruction = self.error.to_instruction()

    @abstractmethod
    def build_error(self):
        """
        Se tiene que devolver un qiskit_aer.noise.QuantumError de un qubit
        """
        raise NotImplementedError
    
    def apply(self, qc : QuantumCircuit, qubit: int=0):
        """
        Genera el canal de ruido sobre el qubit 0 del circuito
        """
        qc.append(self.instruction, [qubit])
        return qc
    
    def __repr__(self):
        return f"{self.name}(p={self.p})"