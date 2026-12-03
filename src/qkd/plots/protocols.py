"""
BB84 vs B92 vs E91 frente al ruido depolarizing: eficiencia de tamizado,
QBER y key rate. Todo se mide; solo se superpone teoría donde es inequívoca
(BB84: Q = p/2 con la convención rho -> (1-p) rho + p I/2).
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import col, run_sweep, sweep_values, qber_threshold, qber_pauli, subtitle, finish

PROTOCOLS = [("BB84", "o"), ("B92", "s"), ("E91", "^")]


def run(args, make_factory):
    noise = args.noise if args.noise != "none" else "depolarizing"
    values = sweep_values(args, 0.0, 0.3, 10)
    p = np.array(values)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    for name, marker in PROTOCOLS:
        res = run_sweep(
            f"{name} | {noise}",
            lambda v, seed, name=name: make_factory(name, noise, v, "none", 0.0)(seed),
            values, args)
        axes[0].plot(p, col(res, "sifted_length_mean") / args.qubits, marker + "-", label=name)
        axes[1].errorbar(p, col(res, "qber_mean"), yerr=col(res, "qber_std"), fmt=marker + "-",
                         capsize=3, label=name)
        axes[2].plot(p, col(res, "key_rate_mean"), marker + "-", label=name)

    if noise == "depolarizing":
        axes[1].plot(p, qber_pauli(p), "k--", lw=1, label="BB84 teoría: p/2")
    axes[1].axhline(qber_threshold(), color="gray", ls="-.", lw=1)

    axes[0].set_ylabel("longitud tamizada / qubits enviados")
    axes[0].set_title("Eficiencia de tamizado")
    axes[1].set_ylabel("QBER")
    axes[1].set_title("QBER")
    axes[2].set_ylabel("key rate (bits finales / qubit)")
    axes[2].set_title("Clave final")
    for ax in axes:
        ax.set_xlabel(f"ruido {noise}, p")
        ax.legend(fontsize=8)
    fig.suptitle(f"Comparativa de protocolos | {subtitle(args)}")
    finish(fig, args)