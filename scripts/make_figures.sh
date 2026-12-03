#!/usr/bin/env bash
# Genera TODOS los resultados del proyecto: tabla de experimentos individuales + las 6 gráficas.
#
#   scripts/make_figures.sh preview     # rápido (para comprobar que todo funciona)
#   scripts/make_figures.sh final       # tamaños de las figuras definitivas (por defecto)
#   SEED=7 scripts/make_figures.sh      # otra semilla (con la misma semilla, resultados idénticos)
#
# Salidas:  docs/results/single_runs.txt   docs/figures/*.png
set -euo pipefail
cd "$(dirname "$0")/.."                      # raíz del proyecto

MODE="${1:-final}"
SEED="${SEED:-1}"
PY="${PY:-python3}"
case "$MODE" in
  preview) Q=300;  QL=300;  R=15 ;;
  final)   Q=1000; QL=2000; R=60 ;;
  *) echo "uso: $0 [preview|final]" >&2; exit 2 ;;
esac

export MPLBACKEND=Agg                        # sin ventanas: solo guarda los PNG
FIG=docs/figures; RES=docs/results
mkdir -p "$FIG" "$RES"

echo "=== Modo: $MODE | qubits=$Q (largo: $QL) | runs=$R | seed=$SEED ==="

# ---------- 1. experimentos individuales ----------
echo; echo "=== 1/2 Experimentos individuales -> $RES/single_runs.txt ==="
{
  for args in \
    "--protocol BB84" \
    "--protocol B92" \
    "--protocol E91" \
    "--protocol BB84 --noise depolarizing --noise-p 0.06" \
    "--protocol BB84 --noise amplitude_damping --noise-p 0.1" \
    "--protocol BB84 --attack intercept" \
    "--protocol BB84 --attack partial --attack-p 0.3" \
    "--protocol B92 --attack intercept" \
    "--protocol E91 --noise depolarizing --noise-p 0.2"
  do
    # $args sin comillas a propósito: debe separarse en palabras
    $PY -m qkd $args --qubits "$QL" --runs "$R" --seed "$SEED"
  done
} | tee "$RES/single_runs.txt"

# ---------- 2. gráficas ----------
echo; echo "=== 2/2 Gráficas -> $FIG/ ==="
plot() {   # plot <nombre> <fichero> [args extra...]
  local name="$1" file="$2"; shift 2
  $PY -m qkd --plot "$name" "$@" --seed "$SEED" --output "$FIG/$file.png"
}
plot attack_qber    attack_qber            --qubits "$Q"  --runs "$R"
plot noise_channels noise_channels         --qubits "$Q"  --runs "$R"
plot protocols      protocols              --qubits "$Q"  --runs "$R"
plot chsh           chsh                   --qubits "$Q"  --runs "$R"
plot security_curve security_curve         --qubits "$QL" --runs "$R" --sweep noise  --noise depolarizing --sweep-min 0 --sweep-max 0.3 --sweep-points 13
plot security_curve security_curve_attack  --qubits "$QL" --runs "$R" --sweep attack --attack partial
plot budget         budget                 --qubits "$QL" --runs "$R"

echo; echo "Listo. Figuras en $FIG/ y tabla en $RES/single_runs.txt"