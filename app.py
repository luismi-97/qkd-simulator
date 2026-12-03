"""
Interfaz web interactiva (Streamlit) para el simulador QKD.

Reutiliza el motor entero sin duplicar lógica.
"""

import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
 
from qkd.cli import protocols, noise_models, attacks, build_protocol_factory
from qkd.analysis.statistics import run_experiment, sweep_experiment
 
 
st.set_page_config(page_title="QKD Simulator", page_icon="🔑", layout="wide")
 
st.title("🔑 Quantum Key Distribution Simulator")
st.caption(
    "BB84 · B92 · E91 — con modelos de ruido, ataques de Eve, corrección de "
    "errores y amplificación de privacidad. Motor: Qiskit + Qiskit Aer."
)
 
# --------------------------------------------------------------------------
# Panel de parámetros (barra lateral)
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("Parámetros")
    mode = st.radio(
        "Modo", ["Simulación única", "Curva de seguridad (barrido)"],
        help="'Simulación única' ejecuta un experimento con parámetros fijos. "
             "'Curva de seguridad' repite el experimento variando un parámetro "
             "para ver cuándo el protocolo empieza a abortar.",
    )
    st.divider()
 
    if mode == "Simulación única":
        protocol_name = st.selectbox("Protocol", list(protocols.keys()), index=0)
 
        st.subheader("Noise")
        noise_name = st.selectbox(
            "Modelo de ruido", list(noise_models.keys()),
            index=list(noise_models.keys()).index("depolarizing"),
        )
        noise_p = 0.0
        if noise_name != "none":
            noise_p = st.slider("Intensidad del ruido (p)", 0.0, 1.0, 0.10, 0.01)
 
        st.subheader("Attack")
        attack_options = list(attacks.keys())
        if protocol_name == "E91":
            st.caption("⚠️ E91 no soporta ataques todavía (ver README).")
            attack_name = "none"
            st.selectbox("Estrategia de ataque", ["none"], index=0, disabled=True)
        else:
            attack_name = st.selectbox("Estrategia de ataque", attack_options, index=0)
 
        attack_p = 0.5
        if attack_name in ("random", "partial"):
            label = "Probabilidad de ataque (p)" if attack_name == "random" else "Fracción interceptada"
            attack_p = st.slider(label, 0.0, 1.0, 0.5, 0.05)
 
        st.subheader("Simulación")
        qubits = st.number_input(
            "Qubits" if protocol_name != "E91" else "Pares entrelazados",
            min_value=10, max_value=20000, value=500, step=10,
        )
        runs = st.number_input("Runs", min_value=1, max_value=5000, value=100, step=10)
        seed = st.number_input("Seed (opcional, 0 = aleatorio)", min_value=0, value=42, step=1)
 
        with st.expander("Opciones avanzadas (post-procesado)"):
            sample_fraction = st.slider("Fracción sacrificada para estimar QBER", 0.01, 0.5, 0.10, 0.01)
            ec_passes = st.slider("Pasadas de Error Correction (Cascade)", 1, 12, 6, 1)
            security_margin = st.slider("Margen de seguridad (Privacy Amplification)", 0, 128, 32, 4)
 
        st.caption(
            f"⏱️ Coste aproximado: Qubits × Runs = {qubits * runs:,} circuitos. "
            "Con valores grandes puede tardar varios minutos."
        )
 
        run_button = st.button("▶️ Ejecutar simulación", type="primary", use_container_width=True)
 
    else:  # ---- Curva de seguridad (barrido) ----
        protocol_name_sweep = st.selectbox("Protocol", list(protocols.keys()), index=0)
 
        sweep_options = ["Ruido"] if protocol_name_sweep == "E91" else ["Ruido", "Ataque"]
        sweep_type = st.radio("Variable a barrer", sweep_options)
        if protocol_name_sweep == "E91":
            st.caption("⚠️ E91 no soporta ataques todavía; solo se puede barrer el ruido.")
 
        if sweep_type == "Ruido":
            noise_choices = [n for n in noise_models if n != "none"]
            sweep_noise_name = st.selectbox(
                "Modelo de ruido a barrer", noise_choices,
                index=noise_choices.index("depolarizing"),
            )
            fixed_attack_name, fixed_attack_p = "none", 0.5
            if protocol_name_sweep != "E91":
                fixed_attack_name = st.selectbox("Ataque fijo (opcional)", list(attacks.keys()), index=0)
                if fixed_attack_name in ("random", "partial"):
                    fixed_attack_p = st.slider("Intensidad del ataque fijo", 0.0, 1.0, 0.5, 0.05)
            fixed_noise_name, fixed_noise_p, sweep_attack_name = None, None, None
            sweep_min, sweep_max = st.slider("Rango de p (ruido)", 0.0, 1.0, (0.0, 0.5))
            x_label = f"Intensidad de ruido -- {sweep_noise_name} (p)"
 
        else:  # Ataque
            sweep_attack_name = st.selectbox(
                "Tipo de ataque a barrer", ["random", "partial"],
                help="Intercept-Resend equivale al extremo p=1.0 de Random/Partial, "
                     "así que ya queda cubierto en el extremo derecho del barrido.",
            )
            fixed_noise_name = st.selectbox("Ruido fijo (opcional)", list(noise_models.keys()), index=0)
            fixed_noise_p = 0.0
            if fixed_noise_name != "none":
                fixed_noise_p = st.slider("Intensidad del ruido fijo", 0.0, 1.0, 0.05, 0.01)
            sweep_noise_name, fixed_attack_name, fixed_attack_p = None, None, None
            sweep_min, sweep_max = st.slider("Rango de intensidad de ataque", 0.0, 1.0, (0.0, 1.0))
            x_label = f"Intensidad de ataque -- {sweep_attack_name}"
 
        n_points = st.slider("Número de puntos", 3, 15, 8)
        qubits_sweep = st.number_input("Qubits/pares por punto", min_value=10, max_value=5000, value=300, step=10)
        runs_sweep = st.number_input("Runs por punto", min_value=1, max_value=1000, value=40, step=5)
        seed_sweep = st.number_input("Seed (0 = aleatoria)", min_value=0, value=42, step=1)
 
        total_circuits = int(qubits_sweep) * int(runs_sweep) * int(n_points)
        st.caption(f"⏱️ Coste aproximado: {n_points} puntos × Qubits × Runs = {total_circuits:,} circuitos.")
 
        sweep_button = st.button("📉 Ejecutar barrido", type="primary", use_container_width=True)
 
 
# --------------------------------------------------------------------------
# MODO: Simulación única
# --------------------------------------------------------------------------
if mode == "Simulación única":
    if run_button:
        factory = build_protocol_factory(
            protocol_name=protocol_name,
            noise_name=noise_name,
            noise_p=noise_p,
            attack_name=attack_name,
            attack_p=attack_p,
        )
        if factory.warning:
            st.warning(factory.warning)
 
        with st.spinner(f"Simulando {qubits * runs:,} circuitos..."):
            stats = run_experiment(
                factory,
                n_qubits=int(qubits),
                n_runs=int(runs),
                sample_fraction=sample_fraction,
                ec_passes=ec_passes,
                security_margin=security_margin,
                master_seed=(int(seed) if seed != 0 else None),
            )
 
        st.success(f"Simulación completada: {stats.n_runs} runs de {stats.n_qubits} qubits/pares.")
 
        cols = st.columns(5 if stats.chsh_s_mean is not None else 4)
        qber_txt = f"{stats.qber_mean:.4f}" if stats.qber_mean is not None else "N/A"
        cols[0].metric("QBER medio", qber_txt, f"± {stats.qber_std:.4f}" if stats.qber_std else None)
        cols[1].metric("Long. clave final media", f"{stats.final_key_length_mean:.1f}",
                        f"± {stats.final_key_length_std:.1f}")
        cols[2].metric("Key rate medio", f"{stats.key_rate_mean:.4f}")
        cols[3].metric("Tasa de abortos", f"{stats.abort_rate:.1%}", delta_color="inverse")
        if stats.chsh_s_mean is not None:
            cols[4].metric("S (CHSH) medio", f"{stats.chsh_s_mean:.4f}",
                            f"cota clásica: 2.0 · máx. cuántico: {2*math.sqrt(2):.3f}")
 
        if stats.abort_rate > 0:
            st.info(
                f"🔒 En el {stats.abort_rate:.1%} de las ejecuciones, la clave final "
                "quedó en 0 bits: el protocolo detectó demasiada información filtrada "
                "(por ruido y/o Eve) y correctamente abortaría en vez de entregar una "
                "clave insegura."
            )
 
        df = pd.DataFrame([
            {
                "run": i + 1,
                "QBER": r.qber,
                "Longitud tamizada": r.sifted_length,
                "Bits filtrados (EC)": r.bits_leaked_ec,
                "Longitud clave final": r.final_key_length,
                "Abortado": r.aborted,
                **({"S (CHSH)": r.chsh_s} if r.chsh_s is not None else {}),
            }
            for i, r in enumerate(stats.runs)
        ])
 
        tab1, tab2, tab3 = st.tabs(["📊 Distribuciones", "📋 Tabla de runs", "ℹ️ Detalle"])
 
        with tab1:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**QBER por run**")
                st.bar_chart(df.set_index("run")["QBER"])
            with c2:
                st.markdown("**Longitud de clave final por run**")
                st.bar_chart(df.set_index("run")["Longitud clave final"])
            if "S (CHSH)" in df.columns:
                st.markdown("**Parámetro S (CHSH) por run**")
                st.line_chart(df.set_index("run")["S (CHSH)"])
                st.caption("Línea de referencia: cota clásica S=2.0, máximo cuántico S=2√2≈2.828")
 
        with tab2:
            st.dataframe(df, use_container_width=True, height=400)
            st.download_button(
                "⬇️ Descargar como CSV", df.to_csv(index=False).encode("utf-8"),
                file_name="qkd_simulation_results.csv", mime="text/csv",
            )
 
        with tab3:
            st.markdown(f"""
- **Protocolo**: {protocol_name}
- **Ruido**: {noise_name}{f" (p={noise_p})" if noise_name != "none" else ""}
- **Ataque**: {attack_name}{f" (p={attack_p})" if attack_name in ("random", "partial") else ""}
- **Qubits/pares por run**: {qubits}
- **Runs**: {runs}
- **Fracción sacrificada (estimación QBER)**: {sample_fraction}
- **Pasadas de Error Correction**: {ec_passes}
- **Margen de seguridad (Privacy Amplification)**: {security_margin} bits
- **Semilla**: {seed if seed != 0 else "aleatoria"}
            """)
 
    else:
        st.info("👈 Configura los parámetros en la barra lateral y pulsa **Ejecutar simulación**.")
        st.markdown("""
### Sobre este simulador
Implementa los protocolos **BB84**, **B92** y **E91** sobre un motor
cuántico real (Qiskit + Qiskit Aer), con:
 
- **4 modelos de ruido**: Bit Flip, Phase Flip, Depolarizing, Amplitude Damping
- **3 ataques de Eve**: Intercept-Resend, Random Attack, Partial Intercept
- **Post-procesado completo**: corrección de errores (Cascade simplificado)
  y amplificación de privacidad (hashing de Toeplitz)
- **Análisis estadístico**: agregación de múltiples ejecuciones
 
La métrica más importante es la **tasa de abortos**: cuando el ruido y/o el
ataque son demasiado intensos, la clave final llega a 0 bits — el protocolo
detecta la inseguridad del canal y correctamente rehúsa entregar una clave,
en vez de entregar una insegura. Prueba el modo **"Curva de seguridad"** en
la barra lateral para ver esto en una gráfica.
        """)
 
# --------------------------------------------------------------------------
# MODO: Curva de seguridad (barrido)
# --------------------------------------------------------------------------
else:
    if sweep_button:
        values = list(np.linspace(sweep_min, sweep_max, int(n_points)))
 
        if sweep_type == "Ruido":
            def factory_for_value(v, seed):
                return build_protocol_factory(
                    protocol_name=protocol_name_sweep,
                    noise_name=sweep_noise_name, noise_p=v,
                    attack_name=fixed_attack_name, attack_p=fixed_attack_p,
                )(seed)
        else:
            def factory_for_value(v, seed):
                return build_protocol_factory(
                    protocol_name=protocol_name_sweep,
                    noise_name=fixed_noise_name, noise_p=fixed_noise_p,
                    attack_name=sweep_attack_name, attack_p=v,
                )(seed)
 
        with st.spinner(f"Ejecutando barrido: {n_points} puntos × {runs_sweep} runs × {qubits_sweep} qubits..."):
            results = sweep_experiment(
                factory_for_value, values,
                n_qubits=int(qubits_sweep), n_runs=int(runs_sweep),
                master_seed=(int(seed_sweep) if seed_sweep != 0 else None),
            )
 
        sweep_df = pd.DataFrame([
            {
                "parámetro": v,
                "QBER medio": s.qber_mean,
                "Key rate medio": s.key_rate_mean,
                "Tasa de abortos (%)": s.abort_rate * 100,
                "Long. clave final media": s.final_key_length_mean,
            }
            for v, s in results
        ])
 
        st.success(f"Barrido completado: {n_points} puntos.")
 
        fig, ax1 = plt.subplots(figsize=(9, 5))
        color_abort = "#d62728"
        color_qber = "#1f77b4"
 
        ax1.set_xlabel(x_label)
        ax1.set_ylabel("Tasa de abortos (%)", color=color_abort)
        ax1.plot(sweep_df["parámetro"], sweep_df["Tasa de abortos (%)"],
                  marker="o", color=color_abort, linewidth=2.5, label="Tasa de abortos")
        ax1.fill_between(sweep_df["parámetro"], sweep_df["Tasa de abortos (%)"], color=color_abort, alpha=0.15)
        ax1.tick_params(axis="y", labelcolor=color_abort)
        ax1.set_ylim(-5, 105)
        ax1.grid(alpha=0.25)
 
        ax2 = ax1.twinx()
        qber_pct = sweep_df["QBER medio"] * 100
        ax2.set_ylabel("QBER medio (%)", color=color_qber)
        ax2.plot(sweep_df["parámetro"], qber_pct,
                  marker="s", color=color_qber, linewidth=2, linestyle="--", label="QBER medio")
        ax2.tick_params(axis="y", labelcolor=color_qber)
 
        ax1.set_title(f"{protocol_name_sweep}: ¿cuándo deja de ser seguro el canal?")
        fig.tight_layout()
        st.pyplot(fig)
 
        st.caption(
            "🔴 Línea roja (eje izquierdo): % de ejecuciones en las que la clave final quedó "
            "en 0 bits (el protocolo 'aborta'). 🔵 Línea azul discontinua (eje derecho): QBER "
            "medio observado. Fíjate en cómo la tasa de abortos puede pasar bruscamente de ~0% "
            "a ~100% en un rango estrecho -- ese es el punto en el que el protocolo detecta que "
            "el canal ya no es seguro y deja de entregar clave."
        )
 
        st.dataframe(sweep_df, use_container_width=True)
        st.download_button(
            "⬇️ Descargar barrido como CSV", sweep_df.to_csv(index=False).encode("utf-8"),
            file_name="qkd_sweep_results.csv", mime="text/csv",
        )
 
    else:
        st.info("👈 Configura el barrido en la barra lateral y pulsa **Ejecutar barrido**.")
        st.markdown("""
### ¿Qué es la "curva de seguridad"?
En vez de una única simulación, este modo ejecuta el pipeline completo varias
veces variando progresivamente la intensidad del ruido o del ataque, y
representa cómo cambia la **tasa de abortos** (el % de ejecuciones en las
que el protocolo decide no entregar clave por falta de seguridad).
 
Es la gráfica que mejor explica *por qué* QKD es seguro: Eve no necesita
"robar" la clave para que el sistema falle en su contra -- basta con que su
intervención suba el QBER lo suficiente como para que Alice y Bob se den
cuenta (por el test de paridad de Error Correction, o por el test de Bell
en E91) y aborten el protocolo en vez de usar una clave comprometida.
 
**Nota**: cada punto del barrido es un experimento completo (Qubits × Runs
circuitos), así que el coste total es (nº de puntos) × (ese coste). Empieza
con pocos puntos/runs para explorar rápido, y sube después si quieres más
precisión.
        """)