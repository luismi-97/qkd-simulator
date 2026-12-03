"""
Agregación de analysis.statistics con un protocolo sintético (sin Qiskit):
el generador de claves es una fuente aleatoria con tasa de error controlada.
"""

import random
from types import SimpleNamespace

import pytest

from qkd.analysis.statistics import ExperimentStats, RunSummary, run_experiment, sweep_experiment


class FakeProtocol:
    def __init__(self, seed, error=0.0, sift=0.5, chsh=None):
        self.seed, self.error, self.sift, self.chsh = seed, error, sift, chsh

    def run(self, n_qubits):
        rng = random.Random(self.seed)
        n = int(n_qubits * self.sift)
        a = [rng.randint(0, 1) for _ in range(n)]
        b = [x ^ int(rng.random() < self.error) for x in a]
        qber = (sum(x != y for x, y in zip(a, b)) / n) if n else None
        return SimpleNamespace(sifted_length=n, qber=qber, sifted_alice_key=a,
                               sifted_bob_key=b, chsh_s=self.chsh)


def experiment(error=0.0, sift=0.5, chsh=None, n_qubits=2000, n_runs=5, master_seed=1, **kwargs):
    return run_experiment(lambda seed: FakeProtocol(seed, error, sift, chsh),
                          n_qubits=n_qubits, n_runs=n_runs, master_seed=master_seed, **kwargs)


def test_structure_and_counts():
    st = experiment(n_runs=4)
    assert isinstance(st, ExperimentStats)
    assert st.n_runs == 4 and len(st.runs) == 4
    assert all(isinstance(r, RunSummary) for r in st.runs)
    assert st.sifted_length_mean == pytest.approx(1000)


def test_clean_channel_yields_key():
    st = experiment(error=0.0)
    assert st.qber_mean == pytest.approx(0.0, abs=1e-12)
    assert st.abort_rate == 0.0
    assert st.final_key_length_mean > 0
    assert st.key_rate_mean == pytest.approx(st.final_key_length_mean / st.n_qubits)


def test_qber_far_above_threshold_aborts_every_run():
    st = experiment(error=0.25)
    assert st.abort_rate == 1.0
    assert st.final_key_length_mean == 0.0
    assert st.key_rate_mean == 0.0


def test_empty_sifted_key_is_counted_as_abort():
    st = experiment(sift=0.0, n_runs=3)
    assert st.abort_rate == 1.0
    assert st.qber_mean is None
    assert all(r.aborted and r.sifted_length == 0 and r.final_key_length == 0 for r in st.runs)


def test_chsh_is_aggregated_only_when_present():
    assert experiment(chsh=2.5).chsh_s_mean == pytest.approx(2.5)
    assert experiment(chsh=None).chsh_s_mean is None


def test_single_run_has_zero_std():
    st = experiment(n_runs=1)
    assert st.qber_std == 0.0 and st.final_key_length_std == 0.0


def test_master_seed_reproducibility():
    assert experiment(error=0.03, master_seed=7).runs == experiment(error=0.03, master_seed=7).runs
    assert experiment(error=0.03, master_seed=7).runs != experiment(error=0.03, master_seed=8).runs


def test_sweep_returns_ordered_pairs_and_forwards_value():
    seen = []

    def factory_for_value(v, seed):
        seen.append(v)
        return FakeProtocol(seed, error=v)

    values = [0.0, 0.02, 0.3]
    res = sweep_experiment(factory_for_value, values, n_qubits=2000, n_runs=2, master_seed=3)
    assert [v for v, _ in res] == values
    assert set(seen) == set(values)
    rates = [st.key_rate_mean for _, st in res]
    assert rates[0] >= rates[1] >= rates[2]
    assert res[2][1].abort_rate == 1.0


def test_verification_failure_discards_the_run_without_privacy_amplification():
    """Runs con errores residuales tras Cascade: aborted, clave final 0, sin amplify."""
    # con una sola pasada de Cascade quedan errores residuales con QBER 6 %: fuerza la verificación fallida
    st = experiment(error=0.06, n_qubits=4000, n_runs=30, master_seed=2, ec_passes=1)
    failed = [r for r in st.runs if r.remaining_errors > 0]
    assert failed, "con 1 sola pasada de Cascade deberían darse fallos de verificación"
    assert all(r.aborted and r.final_key_length == 0 and r.bits_leaked_ec > 0 for r in failed)
    assert st.verification_failure_rate == pytest.approx(len(failed) / 30)
    verified = [r for r in st.runs if r.remaining_errors == 0 and not r.aborted]
    assert st.key_rate_mean == pytest.approx(sum(r.final_key_length for r in verified) / 30 / 4000)


def test_clean_channel_has_no_verification_failures():
    st = experiment(error=0.0)
    assert st.verification_failure_rate == 0.0
    assert all(r.remaining_errors == 0 for r in st.runs)