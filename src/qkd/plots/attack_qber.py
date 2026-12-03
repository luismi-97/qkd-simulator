"""
QBER y key rate frente a la fracción interceptada por Eve (BB84).

Física: con intercept-resend sobre una fracción f de los qubits, tras el tamizado
(bases de Alice y Bob iguales) Eve acierta la base la mitad de las veces y no
perturba nada; el resto de las veces proyecta en la base equivocada y Bob obtiene
un bit aleatorio, con error 1/2. Por tanto QBER = f * (1/2) * (1/2) = f/4.
Con f=1 se alcanza el 25 %. El umbral QBER ~11 % se cruza en f ~ 0.44.
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import (col, xs, run_sweep, run_single, sweep_values, qber_threshold,
                     subtitle, finish)


def run(args, make_factory):
    values = sweep_values(args, 0.0, 1.0, 11)
    f = np.array(values)
    res = run_sweep(
        "BB84 | partial intercept",
        lambda v, seed: make_factory("BB84", args.noise, args.noise_p, "partial", v)(seed),
        values, args)
    # Punto de control: intercept-resend total debe coincidir con partial(f=1)
    full = run_single("BB84 | intercept-resend", make_factory(
        "BB84", args.noise, args.noise_p, "intercept", 1.0), args)

    qth = qber_threshold()
    ideal = args.noise == "none"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    ax1.errorbar(f, col(res, "qber_mean"), yerr=col(res, "qber_std"), fmt="o-", capsize=3,
                 label="simulación (Partial Intercept)")
    if full.qber_mean is not None:
        ax1.errorbar([1.0], [full.qber_mean], yerr=[full.qber_std], fmt="*", ms=14, color="C3",
                     capsize=3, label="simulación (Intercept-Resend)")
    if ideal:
        ax1.plot(f, f / 4, "k--", label="teoría: Q = f/4")
        ax1.axvline(4 * qth, color="gray", ls=":", lw=1)
        ax2.axvline(4 * qth, color="gray", ls=":", lw=1, label=f"f = 4·Q* = {4 * qth:.2f}")
    ax1.axhline(qth, color="gray", ls="-.", lw=1, label=f"umbral Q* = {qth:.3f}")
    ax1.set_xlabel("fracción interceptada por Eve, f")
    ax1.set_ylabel("QBER")
    ax1.set_title("Eve deja huella: QBER lineal en f")
    ax1.legend()

    ax2.errorbar(f, col(res, "key_rate_mean"), yerr=col(res, "final_key_length_std") / args.qubits,
                 fmt="o-", capsize=3, label="key rate (bits finales / qubit)")
    ax2.set_xlabel("fracción interceptada por Eve, f")
    ax2.set_ylabel("key rate")
    ax3 = ax2.twinx()
    ax3.plot(f, col(res, "abort_rate"), "s--", color="C3", alpha=0.7, label="tasa de abortos")
    ax3.set_ylabel("tasa de abortos")
    ax3.set_ylim(-0.02, 1.05)
    h1, l1 = ax2.get_legend_handles_labels()
    h2_, l2 = ax3.get_legend_handles_labels()
    ax2.legend(h1 + h2_, l1 + l2, loc="center right")
    ax2.set_title("…y la clave se anula al superar el umbral")

    note = "" if ideal else f"  (con ruido {args.noise}, p={args.noise_p}: sin curva teórica)"
    fig.suptitle(f"BB84 + Eve | {subtitle(args)}{note}")
    finish(fig, args)