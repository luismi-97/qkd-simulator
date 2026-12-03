"""
QBER y key rate frente a la intensidad de ruido para los cuatro canales (BB84).

Teoría (estados de BB84, bases equiprobables tras el tamizado, canal aplicado
una vez, parámetro p con la convención Pauli/Kraus estándar):
  - bit flip (X con prob. p):  error p en base Z, 0 en base X      -> Q = p/2
  - phase flip (Z con prob. p): error 0 en base Z, p en base X     -> Q = p/2
  - depolarizing (rho -> (1-p) rho + p I/2): error p/2 en ambas    -> Q = p/2
  - amplitude damping (gamma = p): base Z: solo |1> decae, error gamma/2;
    base X: error (1 - sqrt(1-gamma))/2 (la coherencia se escala por sqrt(1-gamma))
    -> Q = gamma/4 + (1 - sqrt(1-gamma))/4
Los tres canales tipo Pauli dan la misma QBER media (cada uno solo ataca
a una base, o a las dos a medias); amplitude damping es el que se separa.
Si tus operadores de Kraus usan otra parametrización, la discrepancia con las
curvas discontinuas es justo lo que esta gráfica sirve para detectar.
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import (col, run_sweep, sweep_values, qber_threshold, qber_pauli,
                     qber_amplitude_damping, subtitle, finish)

NOISES = {
    "bit_flip": ("Bit flip", "o"),
    "phase_flip": ("Phase flip", "s"),
    "depolarizing": ("Depolarizing", "^"),
    "amplitude_damping": ("Amplitude damping", "D"),
}


def run(args, make_factory):
    values = sweep_values(args, 0.0, 0.5, 11)
    p = np.array(values)
    pp = np.linspace(min(values), max(values), 200)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    for name, (label, marker) in NOISES.items():
        res = run_sweep(
            f"BB84 | {name}",
            lambda v, seed, name=name: make_factory("BB84", name, v, "none", 0.0)(seed),
            values, args)
        ax1.errorbar(p, col(res, "qber_mean"), yerr=col(res, "qber_std"), fmt=marker + "-",
                     capsize=3, ms=5, label=label)
        ax2.plot(p, col(res, "key_rate_mean"), marker + "-", ms=5, label=label)

    ax1.plot(pp, qber_pauli(pp), "k--", lw=1, label="teoría Pauli/depol.: p/2")
    ax1.plot(pp, qber_amplitude_damping(pp), "--", color="gray", lw=1,
             label="teoría amp. damping")
    ax1.axhline(qber_threshold(), color="gray", ls="-.", lw=1)
    ax1.text(p.max(), qber_threshold(), " Q* ≈ 11 %", va="bottom", ha="right", color="gray")
    ax1.set_xlabel("intensidad de ruido p (γ en amplitude damping)")
    ax1.set_ylabel("QBER")
    ax1.set_title("Error inducido por cada canal")
    ax1.legend(fontsize=8)

    ax2.set_xlabel("intensidad de ruido p (γ en amplitude damping)")
    ax2.set_ylabel("key rate (bits finales / qubit)")
    ax2.set_title("Clave final que sobrevive")
    ax2.legend(fontsize=8)

    fig.suptitle(f"BB84 sin ataque | {subtitle(args)}")
    finish(fig, args)