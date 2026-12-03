"""
Se realizan múltiples ejecuciones del pipeline completo:
    Protocol.run() -> error correction -> privacy amplification
"""

import random
import statistics as stats
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from qkd.protocols.base import Protocol
from qkd.postprocessing.error_correction import reconcile
from qkd.postprocessing.privacy_amplification import amplify

@dataclass
class RunSummary:
    # Resumen de una única ejecución (fila de agregación)
    qber: Optional[float]
    sifted_length: int
    bits_leaked_ec: int
    final_key_length: int
    aborted: bool # True si la clave final queda en 0 bits o la verificación falla
    chsh_s: Optional[float] = None # solo se usa en E91
    remaining_errors: int = 0 # errores que Cascade no corrigió; si > 0 la verificación falla

@dataclass
class ExperimentStats:
    # Estadísticas añadidas sobre 'n_runs' ejecuciones
    n_runs: int
    n_qubits: int
    qber_mean: Optional[float]
    qber_std: Optional[float]
    sifted_length_mean: float
    final_key_length_mean: float
    final_key_length_std: float
    key_rate_mean: float
    abort_rate: float
    chsh_s_mean: Optional[float]
    verification_failure_rate: float = 0.0 # fracción de runs con errores residuales tras Cascade
    runs: List[RunSummary] = field(default_factory=list)

def run_experiment(protocol_factory: Callable[[int], Protocol], n_qubits: int, n_runs: int, sample_fraction: float=0.1, ec_passes: int = 8, security_margin: int=32, master_seed: int=None):
    """
    Ejecutamos el pipeline completo 'n_runs' veces y agregamos los resultados.
    'protocol_factory(seed) -> Protocol': funcion que construye una instancia nueva del 
    protocolo para cada run, con la semilla dada (para que Alice/Bob generen bits/bases distintos
    en cada ejecución mientras el experimento sigue siendo reproducible)
    """
    master_rng = random.Random(master_seed)
    run_summaries: List[RunSummary] = []

    for i in range(n_runs):
        run_seed = master_rng.randint(0, 2**31 -1)
        protocol = protocol_factory(run_seed)
        result = protocol.run(n_qubits=n_qubits)

        if result.sifted_length == 0:
            run_summaries.append(RunSummary(qber=result.qber, sifted_length=0, bits_leaked_ec=0, final_key_length=0, aborted=True, chsh_s=result.chsh_s))
            continue
        rec = reconcile(result.sifted_alice_key, result.sifted_bob_key, sample_fraction=sample_fraction, passes=ec_passes, seed=run_seed)
        if rec.remaining_errors > 0:
            # Verificación: tras Cascade, Alice y Bob comprueban que sus claves coinciden (idealizado:
            # comparación exacta, sin coste de fuga adicional). Si no coinciden se descarta el run
            # completo, sin privacy amplification: una clave que no es común no es una clave.
            run_summaries.append(RunSummary(qber=result.qber, sifted_length=result.sifted_length, bits_leaked_ec=rec.bits_leaked, final_key_length=0, aborted=True, chsh_s=result.chsh_s, remaining_errors=rec.remaining_errors))
            continue
        pa = amplify(rec.corrected_bob_key, rec.qber_estimate, rec.bits_leaked, security_margin=security_margin, seed=run_seed)
        run_summaries.append(RunSummary(qber=result.qber, sifted_length=result.sifted_length, bits_leaked_ec=rec.bits_leaked, final_key_length=pa.final_length, aborted=(pa.final_length == 0), chsh_s=result.chsh_s))
    
    qbers = [r.qber for r in run_summaries if r.qber is not None]
    finals = [r.final_key_length for r in run_summaries]
    sifted = [r.sifted_length for r in run_summaries]
    chshs = [r.chsh_s for r in run_summaries if r.chsh_s is not None]
    aborts = [r.aborted for r in run_summaries]
    verif_fails = [r.remaining_errors > 0 for r in run_summaries]

    return ExperimentStats(n_runs=n_runs, n_qubits=n_qubits, qber_mean=stats.mean(qbers) if qbers else None,
                           qber_std=stats.pstdev(qbers) if len(qbers) > 1 else 0.0,
                           sifted_length_mean=stats.mean(sifted) if sifted else 0.0,
                           final_key_length_mean=stats.mean(finals) if finals else 0.0,
                           final_key_length_std=stats.pstdev(finals) if len(finals) > 1 else 0.0,
                           key_rate_mean=stats.mean(f / n_qubits for f in finals) if finals else 0.0,
                           abort_rate=(sum(aborts) / len(aborts)) if aborts else 0.0,
                           chsh_s_mean=stats.mean(chshs) if chshs else None,
                           verification_failure_rate=(sum(verif_fails) / len(verif_fails)) if verif_fails else 0.0,
                           runs=run_summaries)

def sweep_experiment(protocol_factory_for_value: Callable[[float, int], Protocol], values: List[float], n_qubits: int, n_runs: int, sample_fraction: float = 0.1, ec_passes: int = 8, security_margin: int = 32, master_seed: int = None) -> List[tuple]:
    results = []
    for v in values:
        stats = run_experiment(
            lambda seed, v=v: protocol_factory_for_value(v, seed),
            n_qubits=n_qubits,
            n_runs=n_runs,
            sample_fraction=sample_fraction,
            ec_passes=ec_passes,
            security_margin=security_margin,
            master_seed=master_seed,
        )
        results.append((v, stats))
    return results

def print_summary(label: str, stats: ExperimentStats):
    # Mostramos el resumen del ExperimentStats
    print(f"\n=== {label} ===")
    print(f"Runs: {stats.n_runs}  Qubits/run: {stats.n_qubits}")
    if stats.qber_mean is not None:
        print(f"QBER promedio: {stats.qber_mean:.4f} +- {stats.qber_std:.4f}")
    else:
        print(f"QBER promedio: N/A -> ninguna clave preparada tuvo longitud > 0")
    print(f"Longitud promedio: {stats.sifted_length_mean:.1f}")
    print(f"Longitud clave final promedio: {stats.final_key_length_mean:.1f} +- {stats.final_key_length_std:.1f}")
    print(f"Key rate promedio: {stats.key_rate_mean:.4f} [bits clave final / qubit enviado]")
    print(f"Tasa de abortos: {stats.abort_rate:.1%} [runs con clave final = 0 bits o verificación fallida]")
    print(f"Fallos de verificación: {stats.verification_failure_rate:.1%} [runs con errores residuales tras Cascade]")
    if stats.chsh_s_mean is not None:
        print(f"S (CHSH) promedio: {stats.chsh_s_mean:.4f}")