from typing import List, Tuple
from qkd.attacks.base import EveAttack

class PartialInterceptAttack(EveAttack):
    name = "Partial Intercept"

    def __init__(self, fraction: float, seed: int = None):
        if not (0.0 <= fraction <= 1.0):
            raise ValueError("fraction debe estar en [0,1]")

        super().__init__(seed=seed)
        self.fraction = fraction

    def apply(self, alice_bits: List[int], alice_bases: List[int]) -> Tuple[List[int], List[int], List[bool]]:
        n = len(alice_bits)
        n_intercept = round(self.fraction * n)
        indices = self._rng.sample(range(n), n_intercept) if n_intercept > 0 else []

        mask = [False] * n
        for i in indices: 
            mask[i] = True

        eve_bits, eve_bases = self.resend_batch(alice_bits, alice_bases, indices)

        delivered_bits = list(alice_bits)
        delivered_bases = list(alice_bases)
        for i in indices:
            delivered_bits[i] = eve_bits[i]
            delivered_bases[i] = eve_bases[i]

        return delivered_bits, delivered_bases, mask
    
    def __repr__(self):
        return f"{self.name}(fraction={self.fraction})"