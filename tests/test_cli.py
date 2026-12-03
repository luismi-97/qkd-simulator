"""CLI (main.py): construcción de factorías, validación de argumentos y despacho de --plot."""

from types import SimpleNamespace

import pytest

from qkd import cli as main
from qkd.attacks.intercept_resend import InterceptResendAttack
from qkd.attacks.partial_intercept import PartialInterceptAttack
from qkd.attacks.random_attack import RandomAttack
from qkd.noise.depolarizing import DepolarizingNoise
from qkd.plots import PLOT_NAMES


@pytest.fixture
def recorded(monkeypatch):
    """Sustituye BB84/E91 por una clase que solo anota los kwargs con que se construye."""
    calls = []

    class Recorder:
        def __init__(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setitem(main.protocols, "BB84", Recorder)
    monkeypatch.setitem(main.protocols, "E91", Recorder)
    return calls


@pytest.mark.parametrize("attack_name, attack_cls", [
    ("intercept", InterceptResendAttack),
    ("intercept_resend", InterceptResendAttack),
    ("random", RandomAttack),
    ("partial", PartialInterceptAttack),   # regresión: antes nunca se instanciaba
])
def test_factory_instantiates_the_requested_attack(recorded, attack_name, attack_cls):
    factory = main.build_protocol_factory("BB84", "none", 0.1, attack_name, 0.4)
    factory(7)
    kw = recorded[0]
    assert isinstance(kw["attack"], attack_cls)
    assert kw["noise_model"] is None and kw["seed"] == 7


def test_factory_without_attack_or_noise(recorded):
    main.build_protocol_factory("BB84")(3)
    assert recorded[0]["attack"] is None and recorded[0]["noise_model"] is None


def test_factory_builds_the_requested_noise(recorded):
    main.build_protocol_factory("BB84", "depolarizing", 0.2)(1)
    assert isinstance(recorded[0]["noise_model"], DepolarizingNoise)


def test_e91_ignores_attack_with_warning(recorded, capsys):
    factory = main.build_protocol_factory("E91", "none", 0.1, "intercept", 0.5)
    factory(1)
    assert recorded[0]["attack"] is None
    assert factory.warning is not None
    assert "E91" in capsys.readouterr().err


def test_list_option(capsys):
    assert main.main(["--list"]) == 0
    out = capsys.readouterr().out
    for word in ("BB84", "B92", "E91", "depolarizing", "partial", "security_curve"):
        assert word in out


@pytest.mark.parametrize("argv", [
    ["--noise-p", "1.5"], ["--attack-p", "-0.1"], ["--qubits", "0"], ["--runs", "-3"],
    ["--protocol", "XYZ"], ["--plot", "no_existe"],
])
def test_invalid_arguments_exit_with_code_2(argv):
    with pytest.raises(SystemExit) as exc:
        main.main(argv)
    assert exc.value.code == 2


def test_single_experiment_path_and_defaults(monkeypatch):
    """Regresión: la línea duplicada de build_protocol_factory(args) lanzaba KeyError."""
    captured = {}

    def fake_run_experiment(factory, **kwargs):
        captured.update(kwargs, factory=factory)
        return SimpleNamespace()

    monkeypatch.setattr(main, "run_experiment", fake_run_experiment)
    monkeypatch.setattr(main, "print_summary", lambda *a, **k: None)
    assert main.main(["--seed", "4"]) == 0
    assert callable(captured["factory"])
    assert (captured["n_qubits"], captured["n_runs"], captured["master_seed"]) == (500, 1000, 4)


def test_plot_dispatch_and_plot_defaults(monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "run_plot", lambda name, args, mk: seen.update(name=name, args=args, mk=mk))
    assert main.main(["--plot", "chsh"]) == 0
    assert seen["name"] == "chsh" and seen["mk"] is main.build_protocol_factory
    assert (seen["args"].qubits, seen["args"].runs) == (300, 40)


def test_every_plot_name_has_a_module():
    import importlib

    from qkd import plots  # independiente del layout: plots.__name__ es 'plots' o 'qkd.plots'
    for name in PLOT_NAMES:
        assert callable(importlib.import_module(f"{plots.__name__}.{name}").run)