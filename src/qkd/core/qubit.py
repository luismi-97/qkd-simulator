"""
Preparar y medir qubits en las bases estándar: Z (computacional) y X (diagonal)

Convención: 
- basis = 0 -> base Z: {|0>, |1>}
- basis = 0 -> base Z: {|+>, |->}

Cada envío de un qubit se modela como un QuantumCircuit(1, 1) independiente.
Así permitimos intercalar canales de ruido y 'ataques' de Eve entre la preparación Alice 
y la medida Bob simplemente insertando instrucciones en el circuito.
"""

from qiskit import QuantumCircuit

def prepare_qubit(bit: int, basis: int):
    """
    Preparar un circuito de un Qubit codificando 1 'bit' en la base 'basis'.

    basis = 0 (Z): bit 0 -> |0>, bit 1 -> |1>
    basis = 1 (X): bit 0 -> |+>, bit 1 -> |->
    """

    qc = QuantumCircuit(1, 1, name ="alice_prep")
    
    if bit == 1:
        qc.x(0)
    if basis == 1:
        qc.h(0)

    return qc

def add_measurement(qc: QuantumCircuit, basis: int):
    """
    Añadimos la medida de Bob en la base indicada existente.
    Devolvemos el mismo código, modificado in situ, por comodidad.
    """

    if basis == 1:
        qc.h(0)
    qc.measure(0,0)
    return qc

def build_transmission_circuit(bit: int, alice_basis: int, bob_basis: int):
    """
    Construimos circuito completo Alice -> canal -> Bob para un 
    único qubit. Por ahora, sin ruido ni espías.
    """

    qc = prepare_qubit(bit, alice_basis)
    add_measurement(qc, bob_basis)
    return qc