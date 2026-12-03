# QKD Simulator

Simulador académico de **distribución cuántica de claves** en Python y Qiskit. Implementa los protocolos BB84, B92 y E91, con modelos de ruido, ataques de un espía (Eve) y el post-procesado completo hasta la clave final, y permite medir cómo cada factor afecta a su seguridad.

## Qué incluye

- **Protocolos:** BB84, B92 y E91 (con test de Bell, CHSH).
- **Ruido de canal:** bit flip, phase flip, depolarizing y amplitude damping.
- **Ataques de Eve:** intercept-resend, parcial y aleatorio (E91 no admite ataques).
- **Post-procesado:** estimación del QBER, corrección de errores (Cascade simplificado), verificación y privacy amplification (hash de Toeplitz).
- **Estadística reproducible:** cada experimento agrega muchas ejecuciones y, con `--seed`, repite exactamente el mismo resultado.
- **Interfaces:** línea de comandos, gráficas y una app web con Streamlit.

Cualquier protocolo se puede combinar con cualquier ruido y cualquier ataque.

## Instalación

Requiere Python 3.12 o superior (desarrollado con 3.14).

```bash
git clone <url-del-repositorio>
cd qkd_simulator
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"        # añade ".[app]" para la interfaz web
```

## Uso

```bash
# BB84 con ruido depolarizing (p = 0.06): 60 ejecuciones de 2000 qubits
python3 -m qkd --protocol BB84 --noise depolarizing --noise-p 0.06 --qubits 2000 --runs 60 --seed 1

# BB84 con un espía que intercepta todos los qubits
python3 -m qkd --protocol BB84 --attack intercept --qubits 2000 --runs 60 --seed 1

# Una gráfica (se guarda con --output)
python3 -m qkd --plot security_curve --sweep noise --noise depolarizing --output security_curve.png

# Opciones disponibles
python3 -m qkd --list

# Interfaz web
streamlit run app.py
```

Gráficas disponibles (`--plot`): `attack_qber`, `noise_channels`, `protocols`, `chsh`, `security_curve` y `budget`. Para regenerar todos los resultados: `scripts/make_figures.sh`.

## Resultados

El simulador se valida contra la teoría (2000 qubits por ejecución, 60 ejecuciones):

| Magnitud | Simulación | Teoría |
|---|---|---|
| QBER de BB84 con intercept-resend | 0.249 | 0.25 |
| QBER con ataque parcial (f = 0.3) | 0.076 | f/4 = 0.075 |
| QBER de BB84 con depolarizing (p = 0.06) | 0.030 | p/2 = 0.03 |
| QBER de BB84 con amplitude damping (γ = 0.1) | 0.038 | 0.038 |
| Parámetro S de CHSH en E91, sin ruido | 2.83 | 2√2 ≈ 2.83 |
| Fracción de clave tamizada en B92 | 0.25 | 1/4 |

**Clave segura frente al ruido.** Tasa de clave según el QBER medido. La línea discontinua es la tasa asintótica de Shor–Preskill, que se anula en Q ≈ 11 %; con un número finito de qubits la simulación queda por debajo y se anula antes.

![Tasa de clave frente al QBER](docs/figures/security_curve.png)

**Efecto de Eve.** El QBER crece linealmente con la fracción de qubits interceptados (hasta el 25 % si intercepta todos), y la clave desaparece al cruzar el umbral.

![QBER y tasa de clave frente a la fracción interceptada](docs/figures/attack_qber.png)

**Violación de Bell en E91.** El parámetro S de CHSH baja con el ruido y deja de violar el límite clásico (S ≤ 2) hacia p ≈ 0.16.

![Parámetro CHSH frente al ruido](docs/figures/chsh.png)

## Limitaciones conocidas

- La corrección de errores es una versión **simplificada de Cascade**, sin backtracking: a veces deja errores residuales. La verificación descarta esas ejecuciones, que cuentan como abortos.
- La verificación es ideal: compara las claves exactamente, sin contabilizar la información que revelaría un hash real.
- Con un número finito de qubits, la clave se anula antes del umbral asintótico del 11 %.
- Solo se simulan ataques de tipo intercept-resend; no ataques colectivos ni coherentes.

## Estructura

```
src/qkd/
├── core/            # backend de Qiskit Aer, preparación y medida de qubits
├── protocols/       # BB84, B92, E91
├── noise/           # canales de ruido
├── attacks/         # ataques de Eve
├── postprocessing/  # Cascade y privacy amplification
├── analysis/        # estadística: run_experiment, sweep_experiment
├── plots/           # gráficas
└── cli.py           # línea de comandos (python3 -m qkd)
app.py               # interfaz web (Streamlit)
tests/               # tests unitarios y de validación física
scripts/             # generación de resultados
docs/figures/        # figuras
```

## Tests

```bash
pytest -m "not slow"   # rápidos, sin simulación cuántica
pytest                 # todos, incluida la validación física con Qiskit Aer
```

## Licencia

[MIT](LICENSE)