"""
Implementación del protocolo E91: a diferencia de los otros, Alice no prepara y envía; una fuente genera
un par entrelazado (estado de Bell |ɸ+>) y envía un qubit a Alice y el otro a Bob.
La seguridad no viene de estados no ortogonales, sino de la propia física cuántica:
si Eve intercepta uno de los dos qubits, el entrelazamiento se degrada y es detectable
mediante una violación de la desigualdad de Bell (test CHSH).

Ángulos de medida en convención estándar (Ekert):
    Alice: a1 = 0º, a2 = 45º, a3 = 90º
    Bob: b1 = 45º, b2 = 90º, b3 = 135º

De las 9 combinaciones posibles (Alice x Bob, cada uno elige al azar 1 de sus 3 
ángulos por cada par):
    - 2/9 generan la clave: (a2, b1) y (a3, b2) -- el mismo ángulo en ambos lados,
    correlación perfecta (E=+1) en ausencia de ruido/Eve, así que alice_bit == bob_bit directamente.
    - 4/9 se usan para el test chsh: (a1, b1), (a1, b3), (a3, b1), (a3, b3).
    Se calcula: S = E(a1, b1) - E(a1, b3) + E(a3, b1) + E(a3, b3)
    Mecánica cuántica ideal -> S = 2*√2 ~2.828.
    Cualquier teoría de variables ocultas local -> S <= 2.
    Si Eve interviene (o hay ruido fuerte), S cae hacia el límite clásico -> es la alarma que sustituye al QBER de detección del resto de protocolos.
    - 3/9 se descartan pues no aportan ni a la clave ni al test.

Limitación conocida: los ataques de Eve actuales están modelados para BB84 y B92 y no representan correctamente un ataque sobre un par entrelazado --
interceptar un fotón de un par de Bell colapsa el entrelazamiento de una forma distinta a medir y reenviar un estado producto. Implementarlo bien requeriría una clase de ataque específica para pares entrelazados (pendiente). De momento E91 no acepta ataques.
"""

import random
from typing import List, Optional, Tuple

from qiskit_aer import AerSimulator

from qkd.core.entangled_pair import prepare_bell_pair, add_basis_rotation
from qkd.core.backend import make_backend
from qkd.protocols.base import Protocol, RunResult

alice_angles = [0, 45, 90]
bob_angles = [45, 90, 135]

key_combos = {(1, 0), (2, 1)}
chsh_combos = ((0, 0), (0, 2), (2, 0), (2, 2))
chsh_signs = (+1, -1, +1, +1)

class E91(Protocol):
    name = "E91"

    def __init__(self, noise_model=None, attack=None, seed: int=None):
        if attack is not None:
            raise NotImplementedError("E91 no soporta actualmente ataques de Eve")
        super().__init__(noise_model=noise_model, attack=attack)
        self.backend = make_backend()
        self._rng = random.Random(seed)

    def run(self, n_qubits: int):
        # n_qubits es el número de pares entrelazados generados
        n_pairs = n_qubits
        alice_choices = [self._rng.randint(0, 2) for i in range(n_pairs)]
        bob_choices = [self._rng.randint(0, 2) for i in range(n_pairs)]

        circuits = []
        for i in range(n_pairs):
            qc = prepare_bell_pair()
            if self.noise_model is not None:
                # cada qubit atraviesa su propio canal (hacia Alice/hacia Bob)
                qc = self.noise_model.apply(qc, qubit=0)
                qc = self.noise_model.apply(qc, qubit=1)

            add_basis_rotation(qc, 0, alice_angles[alice_choices[i]])
            add_basis_rotation(qc, 1, bob_angles[bob_choices[i]])
            qc.measure(0,0)
            qc.measure(1,1)
            circuits.append(qc)

        job = self.backend.run(circuits, shots=1, memory=True, seed_simulator=self._rng.randint(0, 2**31 - 1))
        result = job.result()

        alice_bits, bob_bits = [], []
        for i in range(n_pairs):
            outcome = result.get_memory(i)[0]
            alice_bits.append(int(outcome[-1]))
            bob_bits.append(int(outcome[-2]))

        key_indices = [i for i in range(n_pairs) if (alice_choices[i], bob_choices[i]) in key_combos]
        chsh_s = self.compute_chsh(alice_choices, bob_choices, alice_bits, bob_bits, n_pairs)

        run_result = RunResult(n_qubits=n_pairs, alice_bits=alice_bits, alice_bases=alice_choices, bob_bits=bob_bits, bob_bases=bob_choices)

        run_result.chsh_s = chsh_s
        run_result.finalize(key_indices)
        return run_result
    
    @staticmethod
    def correlation(alice_choices: List[int], bob_choices: List[int], alice_bits: List[int], bob_bits: List[int], a_idx: int, b_idx: int, n_pairs: int) -> Optional[float]:
        same = diff = 0
        for i in range(n_pairs):
            if alice_choices[i] == a_idx and bob_choices[i] == b_idx:
                if alice_bits[i] == bob_bits[i]:
                    same += 1
                else:
                    diff +=1
        total = same + diff
        return (same - diff)/total if total > 0 else None
    
    def compute_chsh(self, alice_choices, bob_choices, alice_bits, bob_bits, n_pairs) -> Optional[float]:
        correlations = [self.correlation(alice_choices, bob_choices, alice_bits, bob_bits, a, b, n_pairs) for (a, b) in chsh_combos]

        if any(c is None for c in correlations):
            return None #muestra insuficiente en alguna combinación
        return sum(sign * c for sign, c in zip(chsh_signs, correlations))
