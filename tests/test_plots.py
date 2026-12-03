"""Humo de extremo a extremo: cada gráfica se genera desde la CLI con tamaños diminutos."""

import pytest

from qkd import cli as main
from qkd.plots import PLOT_NAMES

pytestmark = pytest.mark.slow

SMALL = ["--qubits", "80", "--runs", "2", "--sweep-points", "3", "--seed", "1"]


@pytest.mark.parametrize("name", PLOT_NAMES)
def test_plot_is_written_to_disk(name, tmp_path):
    out = tmp_path / f"{name}.png"
    assert main.main(["--plot", name, *SMALL, "--output", str(out)]) == 0
    assert out.exists() and out.stat().st_size > 0


def test_security_curve_attack_sweep(tmp_path):
    out = tmp_path / "sc_attack.png"
    assert main.main(["--plot", "security_curve", "--sweep", "attack", *SMALL, "--output", str(out)]) == 0
    assert out.exists()


def test_no_file_is_written_without_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main.main(["--plot", "budget", *SMALL]) == 0
    assert list(tmp_path.iterdir()) == []