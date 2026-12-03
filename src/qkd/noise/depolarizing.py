"""
Canal despolarizante: probabilidad p de que se cambie el estado por 
el maximizante mixto  I/2, con probabilidad (1-p) se mantiene.

rho -> (1-p) rho + p* I/2

Canal de ruido más simétrico: afecta por igual a cualquier medida, Z o X, 
a diferencia de bit_flip/phase_flip que son direccionales.
"""

from qiskit_aer.noise import depolarizing_error
from qkd.noise.base import NoiseModel

class DepolarizingNoise(NoiseModel):
    name = "Depolarizing"

    def build_error(self):
        # depolarizing_error(p, num_qubits=1)
        return depolarizing_error(self.p, 1)