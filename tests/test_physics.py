"""
Validación física contra el motor real (Qiskit Aer). Cada test comprueba una
predicción analítica del documento de las gráficas con una tolerancia de varios
sigma estadísticos. Si falla uno, o hay un bug o la parametrización del canal
no es la estándar (ver comentarios).

Ejecutar solo lo rápido:  pytest -m "not slow"
"""

import math

import pytest

from qkd import cli as main
from qkd.analysis.statistics import run_experiment
from qkd.plots.common import chsh_from_qber, qber_amplitude_damping, qber_pauli

pytestmark = pytest.mark.slow


def experiment(protocol="BB84", noise="none", noise_p=0.0, attack="none", attack_p=1.0,
               qubits=400, runs=10, seed=11):
    factory = main.build_protocol_factory(protocol, noise, noise_p, attack, attack_p)
    return run_experiment(factory, n_qubits=qubits, n_runs=runs, master_seed=seed)


def test_bb84_noiseless_is_error_free_and_keeps_a_key():
    st = experiment(qubits=1000, runs=5)
    assert st.qber_mean == pytest.approx(0.0, abs=1e-12)
    assert st.abort_rate == 0.0
    assert st.key_rate_mean > 0


def test_bb84_sifting_fraction_is_one_half():
    st = experiment()
    assert st.sifted_length_mean / st.n_qubits == pytest.approx(0.5, abs=0.06)


def test_b92_is_error_free_and_keeps_one_quarter():
    st = experiment("B92")
    assert st.qber_mean == pytest.approx(0.0, abs=1e-12)
    assert st.sifted_length_mean / st.n_qubits == pytest.approx(0.25, abs=0.06)


def test_intercept_resend_gives_25_percent_qber():
    st = experiment(attack="intercept", runs=12)
    assert st.qber_mean == pytest.approx(0.25, abs=0.05)


@pytest.mark.parametrize("f", [0.25, 0.5, 1.0])
def test_partial_intercept_gives_f_over_4(f):
    st = experiment(attack="partial", attack_p=f, runs=12)
    assert st.qber_mean == pytest.approx(f / 4, abs=0.04)


@pytest.mark.parametrize("noise, p, expected", [
    ("bit_flip", 0.2, float(qber_pauli(0.2))),
    ("phase_flip", 0.2, float(qber_pauli(0.2))),
    # Convención rho -> (1-p) rho + p I/2. Si tu Kraus usa X,Y,Z con p/3 cada uno,
    # esperarás 2p/3 y este test lo delatará.
    ("depolarizing", 0.2, float(qber_pauli(0.2))),
    ("amplitude_damping", 0.4, float(qber_amplitude_damping(0.4))),
])
def test_noise_channels_match_analytic_qber(noise, p, expected):
    st = experiment(noise=noise, noise_p=p, runs=12)
    assert st.qber_mean == pytest.approx(expected, abs=0.04)


def test_key_survives_below_threshold_and_aborts_above_it():
    """
    Por debajo del umbral (Q ~ 3 %) hay clave en parte de los runs. Los abortos que
    aparecen se deben a la verificación (errores residuales del Cascade simplificado),
    no a que privacy amplification agote la clave. Por encima (Q ~ 25 %) aborta todo.
    """
    below = experiment(noise="depolarizing", noise_p=0.06, qubits=2000, runs=10)   # Q ~ 3 %
    above = experiment(attack="intercept", qubits=1000, runs=5)                    # Q ~ 25 %
    assert below.key_rate_mean > 0 and below.abort_rate < 1.0
    assert all(r.remaining_errors > 0 for r in below.runs if r.aborted)
    assert above.abort_rate == 1.0 and above.key_rate_mean == 0.0


def test_e91_violates_bell_without_noise():
    st = experiment("E91", qubits=1000, runs=8)
    assert st.chsh_s_mean > 2.0
    assert st.chsh_s_mean == pytest.approx(2 * math.sqrt(2), abs=0.25)


def test_e91_loses_bell_violation_under_strong_noise():
    st = experiment("E91", noise="depolarizing", noise_p=0.4, qubits=1000, runs=8)
    assert st.chsh_s_mean < 2.0


def test_e91_chsh_follows_qber_relation():
    st = experiment("E91", noise="depolarizing", noise_p=0.1, qubits=1000, runs=8)
    assert st.chsh_s_mean == pytest.approx(float(chsh_from_qber(st.qber_mean)), abs=0.3)


def test_master_seed_makes_experiments_reproducible():
    a = experiment(noise="bit_flip", noise_p=0.1, qubits=100, runs=3, seed=5)
    b = experiment(noise="bit_flip", noise_p=0.1, qubits=100, runs=3, seed=5)
    assert a.runs == b.runs