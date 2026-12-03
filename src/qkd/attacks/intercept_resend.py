from typing import List, Tuple
from qkd.attacks.base import EveAttack

class InterceptResendAttack(EveAttack):
    name = "Intercept-Resend"
    def apply(self, alice_bits: List[int], alice_bases: List[int]) -> Tuple[List[int], List[int], List[bool]]:
        n = len(alice_bits)
        indices = list(range(n))

        eve_bits, eve_bases = self.resend_batch(alice_bits, alice_bases, indices)

        delivered_bits = [eve_bits[i] for i in range(n)]
        delivered_bases = [eve_bases[i]for i in range(n)]
        mask = [True] * n

        return delivered_bits, delivered_bases, mask
        