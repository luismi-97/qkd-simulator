"""
Presupuesto de bits: en qué se gasta cada qubit enviado al subir el ruido.

Descomposición (fracciones de n_qubits, medias sobre runs):
  clave final | revelados en Cascade |
  sacrificio de muestra + compresión de privacy amplification (runs verificados) |
  resto de runs descartados por errores residuales tras Cascade | descartado en el tamizado
La suma es 1. Se calcula solo con RunSummary, run a run:
  'otros' = sifted - leaked_ec - final  (si la verificación pasó).
"""

import numpy as np
import matplotlib.pyplot as plt

from .common import col, run_sweep, sweep_values, subtitle, finish


def run(args, make_factory):
    proto = args.protocol
    noise = args.noise if args.noise != "none" else "depolarizing"
    values = sweep_values(args, 0.0, 0.24, 5)
    res = run_sweep(
        f"{proto} | {noise}",
        lambda v, seed: make_factory(proto, noise, v, args.attack, args.attack_p)(seed),
        values, args)

    n = args.qubits
    final, leak, other, failed, disc, labels = [], [], [], [], [], []
    for v, s in res:
        runs = s.runs
        sifted = np.array([r.sifted_length for r in runs], dtype=float)
        leaked = np.array([r.bits_leaked_ec for r in runs], dtype=float)
        fin = np.array([r.final_key_length for r in runs], dtype=float)
        bad = np.array([r.remaining_errors > 0 for r in runs])   # verificación fallida
        final.append(fin.mean() / n)
        leak.append(leaked.mean() / n)
        failed.append(np.where(bad, sifted - leaked, 0.0).mean() / n)
        other.append(np.where(bad, 0.0, np.maximum(sifted - leaked - fin, 0.0)).mean() / n)
        disc.append((n - sifted.mean()) / n)
        q = s.qber_mean
        labels.append(f"p={v:.2f}\nQBER={q:.3f}" if q is not None else f"p={v:.2f}\nQBER=N/A")

    parts = [
        ("clave final", final),
        ("revelados en Cascade", leak),
        ("muestra QBER + compresión PA", other),
        ("descartado: verificación fallida", failed),
        ("descartado en el tamizado", disc),
    ]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = np.arange(len(values))
    bottom = np.zeros(len(values))
    for label, vals in parts:
        vals = np.array(vals)
        ax.bar(x, vals, bottom=bottom, label=label, width=0.6)
        for xi, b, vi in zip(x, bottom, vals):
            if vi > 0.04:
                ax.text(xi, b + vi / 2, f"{vi:.0%}", ha="center", va="center", fontsize=8)
        bottom += vals
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1)
    ax.set_ylabel("fracción de los qubits enviados")
    ax.set_title(f"{proto}: presupuesto de bits (ruido {noise})")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    fig.suptitle(subtitle(args), y=0.995, fontsize=9)
    finish(fig, args)