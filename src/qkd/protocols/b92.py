"""
Implementación del protocolo B92 como una versión simplificada de BB84 que usa 
solo dos estados no ortogonales en lugar de cuatro.

Codificación de Alice:

bit 0 -> |0> (base Z)
vit 1 -> |+> (base X)

Reutilizamos qubit.py con un truco de notación: 'prepare_qubit' aplica
X si bit==1 y H si basis==1, llamando a 'prepare_qubit' se obtiene:

alice_bit = 0 -> prepare_qubit(0,0) = |0> 
alice_bit = 1 -> prepare_qubit(0,1) = H|0> = |+>

En B92 el bit de Alice hace las veces de base en la misma función compartida.
Esto nos permite reutilizar sin cambios el mismo 'EveAttack' que ya usa BB84.

Medida de Bob y criterio de conclusividad:
Bob elige una base aleatoria (0=Z ó 1=X) y mide. Como |0> y |+> no son ortogonales
hay resultados que son ambiguos y otros que son 'concluyentes' (permiten deducir el bit de Alice con certeza):

- Si Bob mide Z (basis=0) y obtiene 1:
    |0> nunca da 1 en Z -> el estado tenía que ser |+> -> bit=1
- Si Bob mide X (basis=1) y obtiene 1 (equivalente a '-'):
    |+> nunca da '-' en X -> el estado tenía que ser |0> -> bit=0
- Cualquier otro resultado es inconcluso y se descarta.

Sin ruido ni ataque, la fracción de eventos concluyentes es 25% del total
de qubits enviados (frente al ~50% de sifting en BB84) y el QBER sobre esos 
eventos concluyentes es 0.
"""

import random
from qiskit_aer import AerSimulator

from qkd.core.qubit import prepare_qubit, add_measurement
from qkd.core.backend import make_backend
from qkd.protocols.base import Protocol, RunResult

class B92(Protocol):
    name = "B92"

    def __init__(self, noise_model=None, attack=None, seed : int=None):
        super().__init__(noise_model=noise_model, attack=attack)
        self.backend = make_backend()
        self._rng = random.Random(seed)

    def run(self, n_qubits):
        alice_bits = [self._rng.randint(0, 1) for i in range(n_qubits)]
        bob_bases = [self._rng.randint(0, 1) for i in range(n_qubits)]

        encoding_bits = [0] * n_qubits

        if self.attack is not None:
            delivered_bits, delivered_bases, intercepted_mask =  self.attack.apply(encoding_bits, alice_bits)
        else:
            delivered_bits, delivered_bases = encoding_bits, alice_bits
            intercepted_mask = [False] * n_qubits

        circuits = []
        for i in range(n_qubits):
            qc = prepare_qubit(delivered_bits[i], delivered_bases[i])
            if self.noise_model is not None:
                qc = self.noise_model.apply(qc)
            add_measurement(qc, bob_bases[i])
            circuits.append(qc)

        job = self.backend.run(circuits, shots=1, memory=True, seed_simulator=self._rng.randint(0, 2**31 - 1))
        result = job.result()

        bob_bits = []
        conclusive_indices = []
        for i in range(n_qubits):
            outcome = int(result.get_memory(i)[0])
            basis = bob_bases[i]
            if basis == 0 and outcome == 1:
                bob_bits.append(1)
                conclusive_indices.append(i)
            elif basis == 1 and outcome == 1:
                bob_bits.append(0)
                conclusive_indices.append(i)
            else:
                bob_bits.append(-1) #inconcluso -> se descarta

        run_result = RunResult(n_qubits=n_qubits, alice_bits=alice_bits, 
                               alice_bases=list(alice_bits), bob_bits=bob_bits, bob_bases=bob_bases)
        run_result.intercepted_mask = intercepted_mask
        run_result.finalize(conclusive_indices)
        return run_result