"""
Key rate frente a QBER medido: la gráfica central del proyecto.

Para BB84 se superpone la tasa asintótica de Shor-Preskill por qubit enviado,
    r(Q) = s * (1 - 2 h(Q)),   s = fracción tamizada medida (~1/2),
que se anula en Q* ~ 11 %. La simulación queda por debajo por efectos de
tamaño finito: fracción sacrificada para estimar QBER, fuga real de Cascade
(mayor que h(Q) ideal) y margen de seguridad. Se barre ruido o ataque
(--sweep noise|attack); x es siempre la QBER medida, así que ambos barridos
caen sobre la misma curva.
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import (bb84_rate, col, run_sweep, sweep_values, qber_threshold,
                     subtitle, finish)


def run(args, make_factory):
    proto = args.protocol
    if args.sweep == "noise":
        noise = args.noise if args.noise != "none" else "depolarizing"
        values = sweep_values(args, 0.0, 0.3, 13)
        factory = lambda v, seed: make_factory(proto, noise, v, args.attack, args.attack_p)(seed)
        what = f"ruido {noise}"
    else:
        attack = args.attack if args.attack != "none" else "partial"
        values = sweep_values(args, 0.0, 1.0, 11)
        factory = lambda v, seed: make_factory(proto, args.noise, args.noise_p, attack, v)(seed)
        what = f"ataque {attack}"
    res = run_sweep(f"{proto} | barrido de {what}", factory, values, args)

    qber, qerr = col(res, "qber_mean"), col(res, "qber_std")
    rate = col(res, "key_rate_mean")
    rate_err = col(res, "final_key_length_std") / args.qubits
    sift = float(np.nanmedian(col(res, "sifted_length_mean"))) / args.qubits

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.errorbar(qber, rate, xerr=qerr, yerr=rate_err, fmt="o", capsize=3, label="simulación")
    if proto == "BB84":
        qq = np.linspace(0, 0.2, 400)
        ax.plot(qq, bb84_rate(qq, sift), "k--", label=f"teoría asintótica: {sift:.2f}·(1 - 2h(Q))")
        ax.axvline(qber_threshold(), color="gray", ls="-.", lw=1,
                   label=f"umbral Q* = {qber_threshold():.3f}")
    ax.set_xlabel("QBER medido")
    ax.set_ylabel("key rate (bits finales / qubit enviado)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=-0.005)
    ax.set_title(f"{proto}: clave segura frente a QBER (barrido de {what})")

    ax2 = ax.twinx()
    ax2.plot(qber, col(res, "abort_rate"), "s:", color="C3", alpha=0.7, label="tasa de abortos")
    ax2.set_ylabel("tasa de abortos")
    ax2.set_ylim(-0.02, 1.05)
    h1, l1 = ax.get_legend_handles_labels()
    h2_, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2_, l1 + l2, loc="center right")
    fig.suptitle(subtitle(args), y=0.995, fontsize=9)
    finish(fig, args)