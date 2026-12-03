"""
Utilidades para E91: preparación de un par entrelazado (estado de Bell |ɸ+>)
y medida de cada qubit a lo largo de un eje arbitrario de plano X-Z de la esfera de Bloch,
parametrizado por un ángulo en grados (en vez de base binaria Z/X de BB84 y B92).

Convención verificada empíricamente:
    E(theta_a, theta_b) = cos(theta_a - theta_b)
donde E es la correlación, +1 = siempre coinciden y -1 = siempre opuestos,
entre las medidas de Alice y Bob cuando ambos qubits del par de Bell se rotan 
con 'add_basis_rotation' antes de medir la base computacional.
"""

import numpy as np
from qiskit import QuantumCircuit

def prepare_bell_pair():
    """
    Prepara el estado de Bell |ɸ+> = 1/√2(|00> + |11>) en un circuito 
    de 2 qubits / 2 bits clásicos.
    Qubit 0 -> viaja hacia Alice. Qubit 1 -> viaja hacia Bob.
    """
    qc = QuantumCircuit(2, 2, name="epr_pair")
    qc.h(0)
    qc.cx(0, 1)
    return qc

def add_basis_rotation(qc, qubit, angle):
    """
    Rotación del eje de medida del qubit indicado al ángulo dado 
    (grados en el plano X-Z de la esfera de Bloch) antes de medir en Z.
    """
    theta = np.radians(angle)
    qc.ry(-theta, qubit)
    return qc
