from typing import List, Tuple
from qkd.attacks.base import EveAttack

class RandomAttack(EveAttack):
    name = "Random Attack"

    def __init__(self, attack_probability: float, seed: int = None):
        if not (0.0 <= attack_probability <= 1.0):
            raise ValueError("attack_probability debe estar en [0, 1]")
        super().__init__(seed=seed)
        self.attack_probability = attack_probability

    def apply(self, alice_bits: List[int], alice_bases: List[int]) -> Tuple[List[int], List[int], List[bool]]:
        n = len(alice_bits)
        mask = [self._rng.random() < self.attack_probability for i in range(n)]
        indices = [i for i, attacked in enumerate(mask) if attacked]

        eve_bits, eve_bases = self.resend_batch(alice_bits, alice_bases, indices)

        delivered_bits = list(alice_bits)
        delivered_bases = list(alice_bases)
        for i in indices:
            delivered_bits[i] = eve_bits[i]
            delivered_bases[i] = eve_bases[i]
        
        return delivered_bits, delivered_bases, mask
    
    def __repr__(self):
        return f"{self.name}(p={self.attack_probability})"
        