"""
E91: parámetro S de CHSH frente al ruido.

Física: el par de Bell da S = 2*sqrt(2) (cota de Tsirelson); cualquier teoría
de variables ocultas locales cumple S <= 2. Con un canal depolarizing sobre
(un qubit de) el par, las correlaciones se escalan por la visibilidad V = 1-p:
    S = 2*sqrt(2) * V,    QBER = (1 - V)/2   =>   S = 2*sqrt(2) * (1 - 2Q)
La segunda relación no depende de cómo se parametrice el canal: es la
comprobación robusta. Se pierde la violación de Bell (y con ella la seguridad
device-independent) en V = 1/sqrt(2), es decir Q ~ 14.6 %.
Si el ruido se aplicara a ambos qubits, V = (1-p)^2: ajusta VISIBILITY_POWER.
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import SQRT2, chsh_from_qber, col, run_sweep, sweep_values, subtitle, finish

VISIBILITY_POWER = 2   # V = (1-p)^2: el canal actúa sobre ambos qubits del par


def run(args, make_factory):
    noise = args.noise if args.noise != "none" else "depolarizing"
    values = sweep_values(args, 0.0, 0.5, 11)
    p = np.array(values)
    res = run_sweep(
        f"E91 | {noise}",
        lambda v, seed: make_factory("E91", noise, v, "none", 0.0)(seed), values, args)

    s_mean = col(res, "chsh_s_mean")
    s_std = np.array([
        np.std([r.chsh_s for r in st.runs if r.chsh_s is not None] or [np.nan])
        for _, st in res])
    qber = col(res, "qber_mean")
    qber_err = col(res, "qber_std")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    pp = np.linspace(min(values), max(values), 200)
    ax1.errorbar(p, s_mean, yerr=s_std, fmt="o-", capsize=3, label="simulación")
    if noise == "depolarizing":
        ax1.plot(pp, 2 * SQRT2 * (1 - pp) ** VISIBILITY_POWER, "k--", lw=1,
                 label=f"teoría: 2√2 (1-p)^{VISIBILITY_POWER}")
    ax1.axhline(2 * SQRT2, color="C2", ls=":", label="Tsirelson 2√2")
    ax1.axhline(2.0, color="C3", ls=":", label="límite clásico 2")
    ax1.set_xlabel(f"ruido {noise}, p")
    ax1.set_ylabel("S (CHSH)")
    ax1.set_title("La violación de Bell se degrada con el ruido")
    ax1.legend(fontsize=8)

    qq = np.linspace(0, 0.3, 200)
    ax2.errorbar(qber, s_mean, xerr=qber_err, yerr=s_std, fmt="o", capsize=3, label="simulación")
    ax2.plot(qq, chsh_from_qber(qq), "k--", lw=1, label="teoría: S = 2√2 (1 - 2Q)")
    ax2.axhline(2.0, color="C3", ls=":")
    ax2.axvline((1 - 1 / SQRT2) / 2, color="gray", ls="-.", lw=1,
                label=f"S = 2 en Q = {(1 - 1 / SQRT2) / 2:.3f}")
    ax2.fill_between(qq, 0, 2.0, color="C3", alpha=0.08)
    ax2.set_xlim(0, 0.3)
    ax2.set_xlabel("QBER")
    ax2.set_ylabel("S (CHSH)")
    ax2.set_title("S frente a QBER (independiente del canal)")
    ax2.legend(fontsize=8)
    fig.suptitle(f"E91 | {subtitle(args)}")
    finish(fig, args)