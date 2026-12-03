"""El estado que llega a Bob es el que reenvía Eve, no el que envió Alice."""
import statistics
import pytest
from qkd.protocols.bb84 import BB84
from qkd.attacks.intercept_resend import InterceptResendAttack

pytestmark = pytest.mark.slow


class FlipAllAttack:
    """Eve voltea todos los bits, en la misma base: Bob (misma base que Alice) falla siempre."""
    def apply(self, bits, bases):
        return [1 - b for b in bits], list(bases), [True] * len(bits)


class IdentityAttack:
    """Eve reenvía exactamente lo recibido: no debe cambiar nada."""
    def apply(self, bits, bases):
        return list(bits), list(bases), [True] * len(bits)


def test_bb84_uses_the_states_delivered_by_eve():
    assert BB84(attack=FlipAllAttack(), seed=1).run(200).qber == 1.0


def test_identity_attack_leaves_the_channel_untouched():
    assert BB84(attack=IdentityAttack(), seed=1).run(200).qber == 0.0


def test_intercept_resend_gives_about_25_percent_qber():
    q = [BB84(attack=InterceptResendAttack(seed=s + 1), seed=s).run(400).qber for s in range(10)]
    assert statistics.mean(q) == pytest.approx(0.25, abs=0.05)