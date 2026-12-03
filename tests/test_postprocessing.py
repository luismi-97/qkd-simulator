"""Error correction (Cascade simplificado) y privacy amplification (Toeplitz)."""

import importlib
import random

import pytest

from qkd.postprocessing.error_correction import reconcile
from qkd.postprocessing.privacy_amplification import amplify


def noisy_pair(n=2000, error=0.03, seed=0):
    rng = random.Random(seed)
    a = [rng.randint(0, 1) for _ in range(n)]
    b = [x ^ int(rng.random() < error) for x in a]
    return a, b


def test_reconcile_estimates_qber_and_bounds_leakage():
    a, b = noisy_pair(error=0.03)
    rec = reconcile(a, b, sample_fraction=0.1, passes=6, seed=1)
    assert rec.qber_estimate == pytest.approx(0.03, abs=0.05)
    assert 0 <= rec.bits_leaked <= len(a)
    assert len(rec.corrected_bob_key) <= len(a)


def test_reconcile_leaks_more_when_channel_is_noisier():
    leaks = []
    for e in (0.01, 0.05, 0.10):
        a, b = noisy_pair(error=e, seed=2)
        leaks.append(reconcile(a, b, sample_fraction=0.1, passes=6, seed=1).bits_leaked)
    assert leaks[0] <= leaks[1] <= leaks[2]


def test_reconcile_is_deterministic_given_seed():
    a, b = noisy_pair()
    r1 = reconcile(a, b, sample_fraction=0.1, passes=6, seed=5)
    r2 = reconcile(a, b, sample_fraction=0.1, passes=6, seed=5)
    assert (r1.qber_estimate, r1.bits_leaked, list(r1.corrected_bob_key)) == \
           (r2.qber_estimate, r2.bits_leaked, list(r2.corrected_bob_key))


def total_errors(a, b):
    return sum(x != y for x, y in zip(a, b))


def test_reconcile_does_not_modify_its_inputs():
    a, b = noisy_pair(error=0.05, seed=3)
    a0, b0 = list(a), list(b)
    reconcile(a, b, sample_fraction=0.1, passes=6, seed=1)
    assert a == a0 and b == b0


def test_reconcile_different_seeds_give_different_runs():
    a, b = noisy_pair(error=0.05, seed=3)
    leaks = {reconcile(a, b, sample_fraction=0.1, passes=6, seed=s).bits_leaked for s in range(6)}
    assert len(leaks) > 1          # la semilla controla de verdad el muestreo y las permutaciones


def test_reconcile_lengths_and_error_accounting():
    """Todo error inicial es de la muestra (descartada), se corrigió o sigue ahí."""
    n, frac = 2000, 0.1
    a, b = noisy_pair(n=n, error=0.03, seed=4)
    rec = reconcile(a, b, sample_fraction=frac, passes=6, seed=2)

    sample_size = min(max(1, round(frac * n)), n)
    assert rec.initial_length == n
    assert rec.final_length == n - sample_size == len(rec.alice_key) == len(rec.corrected_bob_key)
    assert rec.remaining_errors == total_errors(rec.alice_key, rec.corrected_bob_key)
    sample_mismatches = round(rec.qber_estimate * sample_size)
    assert total_errors(a, b) == sample_mismatches + rec.errors_corrected + rec.remaining_errors


def test_reconcile_clean_key_leaks_exactly_one_parity_bit_per_pass():
    rng = random.Random(0)
    a = [rng.randint(0, 1) for _ in range(1000)]
    rec = reconcile(a, list(a), sample_fraction=0.1, passes=6, seed=1)
    assert rec.qber_estimate == 0.0
    assert rec.errors_corrected == 0 and rec.remaining_errors == 0
    assert rec.bits_leaked == 6     # k = n: un solo bloque por pasada


@pytest.mark.parametrize("error", [0.02, 0.03, 0.06])
def test_reconcile_corrects_the_bulk_of_the_errors(error):
    """
    Cascade simplificado (sin backtracking): no garantiza clave idéntica, pero debe
    eliminar la gran mayoría de los errores. Medido: queda ~3-9 % de los errores
    iniciales. Con semillas fijas el resultado es determinista.
    """
    corrected = remaining = 0
    for seed in range(30):
        a, b = noisy_pair(n=4000, error=error, seed=seed)
        rec = reconcile(a, b, sample_fraction=0.1, passes=6, seed=seed)
        corrected += rec.errors_corrected
        remaining += rec.remaining_errors
    assert remaining <= 0.25 * (corrected + remaining)


def spy_block_sizes(monkeypatch, **kwargs):
    """Ejecuta reconcile (8 pasadas) anotando el tamaño de bloque de cada pasada."""
    ec = importlib.import_module(reconcile.__module__)
    real_run_pass = ec.run_pass
    sizes = []

    def spy(alice, bob, block_size, rng):
        sizes.append(block_size)
        return real_run_pass(alice, bob, block_size, rng)

    monkeypatch.setattr(ec, "run_pass", spy)
    a, b = noisy_pair(n=4000, error=0.03, seed=3)
    rec = reconcile(a, b, sample_fraction=0.1, passes=8, seed=1, **kwargs)
    k1 = max(1, min(rec.final_length, round(0.73 / rec.qber_estimate)))
    return sizes, k1, rec.final_length


def test_default_block_schedule_doubles_twice_then_stays_fixed(monkeypatch):
    sizes, k1, n = spy_block_sizes(monkeypatch)
    assert sizes == [k1, min(2 * k1, n)] + [min(4 * k1, n)] * 6


def test_doubling_passes_none_reproduces_the_classic_schedule(monkeypatch):
    sizes, k1, n = spy_block_sizes(monkeypatch, doubling_passes=None)
    assert sizes == [min(k1 * 2 ** i, n) for i in range(8)]


def residual_failures(**kwargs):
    fails = 0
    for seed in range(60):
        a, b = noisy_pair(n=4000, error=0.03, seed=seed)
        fails += reconcile(a, b, sample_fraction=0.1, passes=8, seed=seed, **kwargs).remaining_errors > 0
    return fails


def test_capped_block_growth_cuts_residual_errors_a_lot():
    """Medido a QBER 3 %: ~6 % de runs con errores residuales frente a ~40 % doblando siempre."""
    assert residual_failures() < 0.5 * residual_failures(doubling_passes=None)


def test_amplify_length_is_nonnegative_and_not_longer_than_input():
    key = [random.Random(0).randint(0, 1) for _ in range(1000)]
    for q in (0.0, 0.02, 0.05, 0.1):
        pa = amplify(key, q, 0, security_margin=32, seed=1)
        assert 0 <= pa.final_length <= len(key)


def test_amplify_length_is_nonincreasing_in_qber():
    key = [random.Random(0).randint(0, 1) for _ in range(1000)]
    lengths = [amplify(key, q, 0, security_margin=32, seed=1).final_length
               for q in (0.0, 0.02, 0.05, 0.08, 0.11, 0.15, 0.2)]
    assert all(x >= y for x, y in zip(lengths, lengths[1:]))


def test_amplify_length_is_nonincreasing_in_leakage_and_margin():
    key = [random.Random(0).randint(0, 1) for _ in range(1000)]
    by_leak = [amplify(key, 0.03, leak, security_margin=32, seed=1).final_length for leak in (0, 100, 300)]
    by_margin = [amplify(key, 0.03, 0, security_margin=m, seed=1).final_length for m in (0, 32, 128)]
    assert by_leak == sorted(by_leak, reverse=True)
    assert by_margin == sorted(by_margin, reverse=True)


def test_amplify_aborts_far_above_threshold():
    key = [random.Random(0).randint(0, 1) for _ in range(1000)]
    assert amplify(key, 0.25, 400, security_margin=32, seed=1).final_length == 0