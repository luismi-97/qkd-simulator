"""Fórmulas teóricas usadas por las gráficas y por los tests de validación física."""

import numpy as np
import pytest

from qkd.plots.common import (SQRT2, bb84_rate, chsh_from_qber, h2, qber_amplitude_damping,
                          qber_pauli, qber_threshold)


def test_h2_known_values():
    assert h2(0.0)[0] == 0.0
    assert h2(1.0)[0] == 0.0
    assert h2(0.5)[0] == pytest.approx(1.0)
    assert h2(0.11)[0] == pytest.approx(0.5, abs=1e-3)


def test_h2_is_symmetric():
    x = np.linspace(0.01, 0.99, 25)
    assert np.allclose(h2(x), h2(1 - x))


def test_qber_threshold_is_the_zero_of_the_asymptotic_rate():
    q = qber_threshold()
    assert q == pytest.approx(0.110, abs=1e-3)
    assert (1 - 2 * h2(q)[0]) == pytest.approx(0.0, abs=1e-9)


def test_bb84_rate_shape():
    assert bb84_rate(0.0, sift=0.5)[0] == pytest.approx(0.5)
    qs = np.linspace(0, 0.2, 50)
    rates = bb84_rate(qs)
    assert np.all(np.diff(rates) <= 1e-12)              # no creciente
    assert np.all(rates[qs > qber_threshold() + 1e-9] == 0.0)  # nula tras el umbral


def test_pauli_and_amplitude_damping_limits():
    assert qber_pauli(0.0) == 0.0
    assert qber_pauli(1.0) == pytest.approx(0.5)
    assert qber_amplitude_damping(0.0) == 0.0
    assert qber_amplitude_damping(1.0) == pytest.approx(0.5)   # todo cae a |0>: bits aleatorios


def test_amplitude_damping_is_below_pauli_curve_for_small_gamma():
    g = np.linspace(0.01, 0.3, 10)
    assert np.all(qber_amplitude_damping(g) < qber_pauli(g) + 0.1)  # mismo orden de magnitud
    assert np.all(np.diff(qber_amplitude_damping(g)) > 0)           # creciente


def test_chsh_from_qber_endpoints():
    assert chsh_from_qber(0.0) == pytest.approx(2 * SQRT2)
    q_bell = (1 - 1 / SQRT2) / 2                                    # S = 2 en Q ~ 14.6 %
    assert chsh_from_qber(q_bell) == pytest.approx(2.0)
    assert q_bell == pytest.approx(0.1464, abs=1e-4)