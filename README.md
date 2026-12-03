# QKD Simulator

Academic **quantum key distribution** simulator in Python and Qiskit. It implements the BB84, B92, and E91 protocols, with noise models, eavesdropper (Eve) attacks, and complete post-processing up to the final key, allowing you to measure how each factor affects its security.

## What's included

- **Protocols:** BB84, B92, and E91 (with Bell test, CHSH).
- **Channel noise:** bit flip, phase flip, depolarizing, and amplitude damping.
- **Eve's attacks:** intercept-resend, partial, and random (E91 does not support attacks).
- **Post-processing:** QBER estimation, error correction (simplified Cascade), verification, and privacy amplification (Toeplitz hash).
- **Reproducible statistics:** each experiment aggregates many runs and, with `--seed`, repeats the exact same result.
- **Interfaces:** command line, plots, and a Streamlit web app.

Any protocol can be combined with any noise and any attack.

## Installation

Requires Python 3.12 or higher (developed with 3.14).

```bash
git clone <repository-url>
cd qkd_simulator
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"        # add ".[app]" for the web interface
```

## Usage

```bash
# BB84 with depolarizing noise (p = 0.06): 60 runs of 2000 qubits
python3 -m qkd --protocol BB84 --noise depolarizing --noise-p 0.06 --qubits 2000 --runs 60 --seed 1

# BB84 with an eavesdropper intercepting all qubits
python3 -m qkd --protocol BB84 --attack intercept --qubits 2000 --runs 60 --seed 1

# A plot (saved with --output)
python3 -m qkd --plot security_curve --sweep noise --noise depolarizing --output security_curve.png

# Available options
python3 -m qkd --list

# Web interface
streamlit run app.py
```

Available plots (`--plot`): `attack_qber`, `noise_channels`, `protocols`, `chsh`, `security_curve`, and `budget`. To regenerate all results: `scripts/make_figures.sh`.

## Results

The simulator is validated against theory (2000 qubits per run, 60 runs):

| Quantity | Simulation | Theory |
|---|---|---|
| BB84 QBER with intercept-resend | 0.249 | 0.25 |
| QBER with partial attack (f = 0.3) | 0.076 | f/4 = 0.075 |
| BB84 QBER with depolarizing (p = 0.06) | 0.030 | p/2 = 0.03 |
| BB84 QBER with amplitude damping (γ = 0.1) | 0.038 | 0.038 |
| CHSH S-parameter in E91, noiseless | 2.83 | 2√2 ≈ 2.83 |
| Sifted key fraction in B92 | 0.25 | 1/4 |

**Secret key vs. noise.** Key rate according to measured QBER. The dashed line is the Shor–Preskill asymptotic rate, which drops to zero at Q ≈ 11%; with a finite number of qubits, the simulation falls below it and drops to zero earlier.

![Key rate vs. QBER](docs/figures/security_curve.png)

**Effect of Eve.** QBER grows linearly with the fraction of intercepted qubits (up to 25% if all are intercepted), and the key vanishes upon crossing the threshold.

![QBER and key rate vs. intercepted fraction](docs/figures/attack_qber.png)

**Bell violation in E91.** The CHSH S-parameter decreases with noise and stops violating the classical limit (S ≤ 2) around p ≈ 0.16.

![CHSH parameter vs. noise](docs/figures/chsh.png)

## Known limitations

- Error correction is a **simplified version of Cascade**, without backtracking: it sometimes leaves residual errors. Verification discards those runs, which count as aborts.
- Verification is ideal: it compares keys exact-match, without accounting for the information a real hash would reveal.
- With a finite number of qubits, the key drops to zero before the 11% asymptotic threshold.
- Only intercept-resend attacks are simulated; collective or coherent attacks are not included.

## Structure

```
src/qkd/
├── core/            # Qiskit Aer backend, qubit preparation and measurement
├── protocols/       # BB84, B92, E91
├── noise/           # noise channels
├── attacks/         # Eve's attacks
├── postprocessing/  # Cascade and privacy amplification
├── analysis/        # statistics: run_experiment, sweep_experiment
├── plots/           # plots
└── cli.py           # command line (python3 -m qkd)
app.py               # web interface (Streamlit)
tests/               # unit and physical validation tests
scripts/             # results generation
docs/figures/        # figures
```

## Tests

```bash
pytest -m "not slow"   # fast, without quantum simulation
pytest                 # all, including physical validation with Qiskit Aer
```

## License

[MIT](LICENSE)