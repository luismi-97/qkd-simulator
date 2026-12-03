"""Utilidades compartidas por los scripts de plots/."""

import numpy as np
import matplotlib.pyplot as plt

from qkd.analysis.statistics import run_experiment, sweep_experiment

SQRT2 = float(np.sqrt(2.0))


# ---------- teoría ----------

def h2(x):
    """Entropía binaria de Shannon h(x) = -x log2 x - (1-x) log2 (1-x)."""
    x = np.atleast_1d(np.asarray(x, dtype=float))
    out = np.zeros_like(x)
    m = (x > 0) & (x < 1)
    out[m] = -x[m] * np.log2(x[m]) - (1 - x[m]) * np.log2(1 - x[m])
    return out


def bb84_rate(q, sift=0.5):
    """Tasa asintótica de Shor-Preskill por qubit enviado: sift * max(0, 1 - 2 h(Q))."""
    return sift * np.clip(1.0 - 2.0 * h2(q), 0.0, None)


def qber_pauli(p):
    """QBER de BB84 con bit flip / phase flip / depolarizing de parámetro p: cada canal
    erra con prob. p en una base y 0 en la otra (o p/2 en ambas): Q = p/2."""
    return np.asarray(p, dtype=float) / 2


def qber_amplitude_damping(gamma):
    """QBER de BB84 con amplitude damping: error gamma/2 en base Z (solo |1> decae) y
    (1 - sqrt(1-gamma))/2 en base X (la coherencia se escala por sqrt(1-gamma))."""
    g = np.asarray(gamma, dtype=float)
    return g / 4 + (1 - np.sqrt(1 - g)) / 4


def chsh_from_qber(q):
    """Relación S = 2*sqrt(2)*(1 - 2Q) de E91 con visibilidad V = 1 - 2Q."""
    return 2 * SQRT2 * (1 - 2 * np.asarray(q, dtype=float))


def qber_threshold():
    """QBER donde 1 - 2 h(Q) = 0 (umbral asintótico de BB84, ~0.110)."""
    lo, hi = 0.0, 0.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if 1.0 - 2.0 * h2(mid)[0] > 0:
            lo = mid
        else:
            hi = mid
    return lo


# ---------- datos ----------

def sweep_values(args, default_min, default_max, default_points):
    lo = default_min if args.sweep_min is None else args.sweep_min
    hi = default_max if args.sweep_max is None else args.sweep_max
    n = default_points if args.sweep_points is None else args.sweep_points
    return np.linspace(lo, hi, n).tolist()


def run_sweep(label, factory_for_value, values, args):
    """Envoltorio de sweep_experiment con los parámetros globales del CLI."""
    print(f"[{label}] {len(values)} puntos x {args.runs} runs x {args.qubits} qubits")
    return sweep_experiment(
        factory_for_value, values,
        n_qubits=args.qubits, n_runs=args.runs,
        sample_fraction=args.sample_fraction, ec_passes=args.ec_passes,
        security_margin=args.security_margin, master_seed=args.seed,
    )


def run_single(label, factory, args):
    print(f"[{label}] {args.runs} runs x {args.qubits} qubits")
    return run_experiment(
        factory, n_qubits=args.qubits, n_runs=args.runs,
        sample_fraction=args.sample_fraction, ec_passes=args.ec_passes,
        security_margin=args.security_margin, master_seed=args.seed,
    )


def xs(results):
    return np.array([v for v, _ in results], dtype=float)


def col(results, attr):
    """Columna de ExperimentStats como array (None -> nan)."""
    return np.array(
        [np.nan if getattr(s, attr) is None else getattr(s, attr) for _, s in results],
        dtype=float,
    )


# ---------- figura ----------

def subtitle(args):
    return f"{args.qubits} qubits/run, {args.runs} runs, seed={args.seed}"


def finish(fig, args):
    """Abre ventana interactiva; guarda en disco solo si se pasó --output."""
    fig.tight_layout()
    if args.output:
        fig.savefig(args.output, dpi=200, bbox_inches="tight")
        print(f"Figura guardada en {args.output}")
    plt.show()