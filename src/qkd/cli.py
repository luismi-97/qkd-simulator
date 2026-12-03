"""
Interfaz de línea de comandos del simulador. Reutiliza todo el motor construido 
en los benchmarks anteriores sin duplicar la lógica: main.py solo traduce argumentos de texto
a los objetos Protocol/NoiseModel/EveAttack correspondientes y llama a
analysis.statistics.run_experiment.

Uso: 
    python3 -m qkd --protocol BB84 --noise depolarizing --noise-p 0.1 \\
                    --attack intercept --qubits 500 --runs 1000
    python3 -m qkd --protocol E91 --qubits 2000 --runs 200 #sin ruido/ataque
    python3 -m qkd --list #ver opciones
    python3 -m qkd --plot security_curve --sweep noise --noise depolarizing \\
                    --sweep-min 0 --sweep-max 0.3 --sweep-points 13 --qubits 300 --runs 40 --seed 1
"""

import argparse
import sys

from qkd.protocols.bb84 import BB84
from qkd.protocols.b92 import B92
from qkd.protocols.e91 import E91

from qkd.noise.bit_flip import BitFlipNoise
from qkd.noise.phase_flip import PhaseFlipNoise
from qkd.noise.depolarizing import DepolarizingNoise
from qkd.noise.amplitude_damping import AmplitudeDampingNoise

from qkd.attacks.intercept_resend import InterceptResendAttack
from qkd.attacks.random_attack import RandomAttack
from qkd.attacks.partial_intercept import PartialInterceptAttack

from qkd.analysis.statistics import run_experiment, print_summary
from qkd.plots import PLOT_NAMES, run_plot

protocols = {"BB84": BB84, "B92": B92, "E91": E91}

noise_models = {"none": None, "bit_flip": BitFlipNoise, "phase_flip": PhaseFlipNoise, "depolarizing": DepolarizingNoise, "amplitude_damping": AmplitudeDampingNoise}

attacks = {"none": None, "intercept": InterceptResendAttack, "intercept_resend": InterceptResendAttack, "random": RandomAttack, "partial": PartialInterceptAttack}

def build_parser():
    parser = argparse.ArgumentParser(prog="qkd-simulator", description="Simulador QKD: BB84/B92/E91 con ruido y espía.")
    parser.add_argument("--protocol", choices=protocols.keys(), default="BB84", help="protocolo QKD a simular (por defecto: BB84)")
    parser.add_argument("--noise", choices=noise_models.keys(), default="none", help="modelo de ruido de canal cuántico (por defecto: none)")
    parser.add_argument("--noise-p", type=float, default=0.1, help="parámetro de intensidad de ruido. Rango [0, 1] (por defecto: 0.1)")
    parser.add_argument("--attack", choices=attacks.keys(), default="none", help="estrategia de ataque de Eve (por defecto: none)")
    parser.add_argument("--attack-p", type=float, default=0.5, help="parámetro de ataque (por defecto: 0.5)")
    parser.add_argument("--qubits", type=int, default=None, help="número de qubits por run (por defecto: 500; 300 con --plot)")
    parser.add_argument("--runs", type=int, default=None, help="número de ejecuciones a agregar (por defecto: 1000; 40 con --plot)")
    parser.add_argument("--sample-fraction", type=float, default=0.1, help="fracción de la clave preparada sacrificada para estimar QBER (por defecto: 0.1")
    parser.add_argument("--ec-passes", type=int, default=8, help="número de pasadas de Cascade simplificado en error correction (por defecto: 8)")
    parser.add_argument("--security-margin", type=int, default=32, help="margen de seguridad extra en privacy amplification (por defecto: 32")
    parser.add_argument("--seed", type=int, default=None, help="Semilla de muestra para reproducibilidad (opcional)")
    parser.add_argument("--plot", choices=PLOT_NAMES, default=None, help="genera una gráfica (scripts en plots/) en lugar de un único experimento")
    parser.add_argument("--sweep", choices=["noise", "attack"], default="noise", help="parámetro a barrer en --plot security_curve (por defecto: noise)")
    parser.add_argument("--sweep-min", type=float, default=None, help="valor mínimo del barrido (por defecto: depende de la gráfica)")
    parser.add_argument("--sweep-max", type=float, default=None, help="valor máximo del barrido (por defecto: depende de la gráfica)")
    parser.add_argument("--sweep-points", type=int, default=None, help="número de puntos del barrido (por defecto: depende de la gráfica)")
    parser.add_argument("--output", default=None, help="si se indica, guarda la figura en este archivo (png/pdf/svg); si no, solo se muestra la ventana")
    parser.add_argument("--list", action="store_true", help="muestra las opciones disponibles para --protocol/--noise/--attack")
    return parser

def print_available_options():
    print("Protocolos disponibles (--protocol):")
    for name in protocols:
        print(f"    - {name}")
    print("\nModelos de ruido disponibles (--noise):")
    for name in noise_models:
        print(f"    - {name}")
    print("\nAtaques de Eve disponibles (--attack):")
    for name in attacks:
        print(f"    - {name}")
    print("\nGráficas disponibles (--plot):")
    for name in PLOT_NAMES:
        print(f"    - {name}")

def build_protocol_factory(protocol_name: str, noise_name: str="none", noise_p: float=0.1, attack_name: str="none", attack_p: float=0.5):
    """
    Funcion para construir 'protocol_factory(seed) -> protocol' que 'run_experiment'
    necesita, a partir de los argumentos de ClI.
    """
    protocol_cls = protocols[protocol_name]
    noise_cls = noise_models[noise_name]
    attack_cls = attacks[attack_name]

    attack_warning = None
    if attack_cls is not None and protocol_name == "E91":
        print("Disclaimer: E91 no soporta espías -> se ignora --attack", file=sys.stderr)
        attack_warning = ("Disclaimer: E91 no soporta espías -> se ignora --attack")
        attack_cls = None
    
    def factory(seed):
        noise_model = noise_cls(noise_p) if noise_cls is not None else None
        attack = None
        if attack_cls is InterceptResendAttack:
            attack = InterceptResendAttack(seed=seed + 1)
        elif attack_cls is RandomAttack:
            attack = RandomAttack(attack_probability=attack_p, seed=seed + 1)
        elif attack_cls is PartialInterceptAttack:
            attack = PartialInterceptAttack(fraction=attack_p, seed=seed + 1)

        return protocol_cls(noise_model=noise_model, attack=attack, seed=seed)
    
    factory.warning = attack_warning
    return factory

def build_protocol_factory_from_args(args: argparse.Namespace):
    """Adapta un argparse.Namespace (CLI) a build_protocol_factory."""
    factory = build_protocol_factory(
        protocol_name=args.protocol,
        noise_name=args.noise,
        noise_p=args.noise_p,
        attack_name=args.attack,
        attack_p=args.attack_p,
    )
    if factory.warning:
        print(f"Aviso: {factory.warning}", file=sys.stderr)
    return factory

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list:
        print_available_options()
        return 0

    if not (0.0 <= args.noise_p <= 1.0):
        parser.error("--noise-p debe estar en [0,1]")
    if not (0.0 <= args.attack_p <= 1.0):
        parser.error("--attack-p debe estar en [0,1]")
    if args.qubits is None:
        args.qubits = 300 if args.plot else 500
    if args.runs is None:
        args.runs = 40 if args.plot else 1000
    if args.qubits <= 0 or args.runs <= 0:
        parser.error("--qubits y --runs deben ser enteros positivos")

    if args.plot:
        # build_protocol_factory se inyecta para evitar un import circular main <-> plots
        run_plot(args.plot, args, build_protocol_factory)
        return 0

    factory = build_protocol_factory_from_args(args)
    label = f"{args.protocol}"
    label += f" | ruido={args.noise}" + (f"(p={args.noise_p})" if args.noise != "none" else "")
    label += f" | ataque={args.attack}" + (f"(p={args.attack_p})" if args.attack in ("random", "partial") else "")
    label += f" | qubits={args.qubits} | runs={args.runs}"
    print(f"Ejecutando: {label}")
    print("(esto puede tardar según --qubits x --runs)")

    stats = run_experiment(
        factory, 
        n_qubits=args.qubits,
        n_runs=args.runs,
        sample_fraction=args.sample_fraction,
        ec_passes=args.ec_passes,
        security_margin=args.security_margin,
        master_seed=args.seed,
    )
    print_summary(label, stats)

    return 0

if __name__ == "__main__":
    sys.exit(main())