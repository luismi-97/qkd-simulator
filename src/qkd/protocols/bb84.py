"""
Implementacion del protocolo BB84

Es la 'Fase 1' del proyecto: funciona sin noise_model ni espías (attack), 
se implementarán más tarde pero esta parte está acondicionada para aceptar
tales condiciones.
"""

import random
from qiskit_aer import AerSimulator

from qkd.core.qubit import prepare_qubit, add_measurement
from qkd.core.backend import make_backend
from qkd.protocols.base import Protocol, RunResult

class BB84(Protocol):
    name = "BB84"

    def __init__(self, noise_model=None, attack=None, seed:int = None):
        super().__init__(noise_model=noise_model, attack=attack)
        self.backend = make_backend()
        self._rng = random.Random(seed)
    
    def run(self, n_qubits:int) -> RunResult:
        alice_bits = [self._rng.randint(0,1) for i in range(n_qubits)]
        alice_bases = [self._rng.randint(0,1) for i in range(n_qubits)]
        bob_bases = [self._rng.randint(0,1) for i in range(n_qubits)]

        # --- Fase Eve (opcional): puede alterar lo que haga Bob ---

        if self.attack is not None:
            delivered_bits, delivered_bases, intercepted_mask = self.attack.apply(alice_bits, alice_bases)
        else:
            delivered_bits, delivered_bases = alice_bits, alice_bases
            intercepted_mask = [False] * n_qubits

        # --- Canal (ruido) + medida de Bob ---

        circuits = []
        for i in range(n_qubits):
            qc = prepare_qubit(delivered_bits[i], delivered_bases[i])
            if self.noise_model is not None:
                qc = self.noise_model.apply(qc)
            add_measurement(qc, bob_bases[i])
            circuits.append(qc)

        #Ejecutamos todos los circuitos en un único batch 
        job = self.backend.run(circuits, shots=1, memory=True, seed_simulator=self._rng.randint(0, 2**31 - 1))
        result = job.result()

        bob_bits = []

        for i in range(n_qubits):
            outcome = result.get_memory(i)[0]
            bob_bits.append(int(outcome))

        run_result = RunResult(n_qubits=n_qubits, alice_bits=alice_bits, 
                               alice_bases=alice_bases, bob_bits=bob_bits,
                               bob_bases=bob_bases)
        
        run_result.intercepted_mask = intercepted_mask
        run_result.compute_sifting()
        return run_result