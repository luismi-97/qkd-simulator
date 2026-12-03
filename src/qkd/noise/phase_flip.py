"""
Canal Phase Flip: con probabilidad p se aplica Z (invierte fase),
con probabilidad (1-p) deja el qubit igual.

rho -> (1-p) rho + p * Z rho Z

No afecta a medidas de base Z, pero sí introduce erroes cuando se mide 
en base X (diagonal) - relevante para BB84/B92 cuando la base usada es X.
"""

from qiskit_aer.noise import pauli_error
from qkd.noise.base import NoiseModel

class PhaseFlipNoise(NoiseModel):
    name = "Phase Flip"

    def build_error(self):
        return pauli_error([('Z', self.p), ('I', 1 - self.p)])
    
    