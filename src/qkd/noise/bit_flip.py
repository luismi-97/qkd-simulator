"""
Canal Bit Flip: con probabilidad p aplica una puerta X (invierte el qubit),
con probabilidad p-1 deja el qubit igual.

rho -> (1-p) rho + p * X rho X 
"""

from qiskit_aer.noise import pauli_error
from qkd.noise.base import NoiseModel

class BitFlipNoise(NoiseModel):
    name = "Bit Flip"

    def build_error(self):
        return pauli_error([('X', self.p), ('I', 1-self.p)])
    
    

