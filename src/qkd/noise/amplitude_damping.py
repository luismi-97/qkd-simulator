"""
Canal de amortiguamiento de amplitud: modela la 
relajación energética T1, es decir, la tendencia de |1> a decaer a |0> con
probabilidad p. Adiferencia de los demás canales, este canal no es simétrico 
entre |0> y |1>, por lo que introduce un sesgo direccional en el error
- relevante para analizar QBER por separado para bits 0 y 1 en Statistical Analysis.

Operadores de Kraus:
K0 = [[1, 0], [0, sqrt(1-p)]]
K1 = [[0, sqrt(p)], [0, 0]]
"""

from qiskit_aer.noise import amplitude_damping_error
from qkd.noise.base import NoiseModel

class AmplitudeDampingNoise(NoiseModel):
    name = "Amplitude Damping"

    def build_error(self):
        # amplitude_damping_error(p) 
        return amplitude_damping_error(self.p)

