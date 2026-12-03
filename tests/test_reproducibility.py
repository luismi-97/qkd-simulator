"""
Misma semilla => mismo RunResult, en los tres protocolos, con ruido y con ataque.

La semilla del protocolo fija bits y bases (random.Random), pero el resultado de las
medidas lo decide el simulador de Aer: si no se le pasa seed_simulator, el ruido, la
medida de Bob (y la de Eve, en intercept-resend) cambian en cada ejecución.
"""

import pytest

from qkd.attacks.intercept_resend import InterceptResendAttack
from qkd.noise.bit_flip import BitFlipNoise
from qkd.protocols.b92 import B92
from qkd.protocols.bb84 import BB84
from qkd.protocols.e91 import E91

pytestmark = pytest.mark.slow

CASES = [
    pytest.param(BB84, True, False, id="BB84-ruido"),
    pytest.param(BB84, False, True, id="BB84-ataque"),
    pytest.param(B92, True, False, id="B92-ruido"),
    pytest.param(B92, False, True, id="B92-ataque"),
    pytest.param(E91, True, False, id="E91-ruido"),
    pytest.param(E91, False, False, id="E91-limpio"),   # sus resultados son aleatorios por naturaleza
]


def run(cls, seed, noise, attack, n_qubits=200):
    protocol = cls(noise_model=BitFlipNoise(0.3) if noise else None,
                   attack=InterceptResendAttack(seed=seed + 1) if attack else None,
                   seed=seed)
    return protocol.run(n_qubits=n_qubits)


@pytest.mark.parametrize("cls, noise, attack", CASES)
def test_same_seed_gives_identical_results(cls, noise, attack):
    assert run(cls, 5, noise, attack) == run(cls, 5, noise, attack)


@pytest.mark.parametrize("cls, noise, attack", CASES)
def test_different_seeds_give_different_results(cls, noise, attack):
    assert run(cls, 1, noise, attack) != run(cls, 2, noise, attack)