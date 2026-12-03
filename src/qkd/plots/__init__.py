"""
Scripts de gráficas del simulador QKD (Hito 11).

Cada módulo expone run(args, make_factory), donde 'make_factory' es
main.build_protocol_factory (se inyecta para evitar imports circulares).
Los módulos se importan de forma perezosa: matplotlib solo se carga si se pide --plot.
"""

import importlib

PLOT_NAMES = [
    "attack_qber",      # QBER y key rate frente a la fracción interceptada por Eve
    "noise_channels",   # QBER y key rate frente a la intensidad de ruido, 4 canales
    "protocols",        # BB84 vs B92 vs E91
    "chsh",             # parámetro S de CHSH en E91
    "security_curve",   # key rate frente a QBER medido (umbral ~11 %)
    "budget",           # en qué se gasta cada qubit enviado
]


def run_plot(name, args, make_factory):
    module = importlib.import_module(f".{name}", package=__name__)
    module.run(args, make_factory)