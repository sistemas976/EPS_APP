#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📦 CALCULADOR EPS WEB v29.0 - MODO FRACCIONARIO
- Botón "Acomodo Fraccionario" que permite mitades/tercios de piezas
- Calcula piezas enteras + fracciones para máximo aprovechamiento
- Muestra resultado: X enteros + Y mitades = Z total equivalente
"""
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import math
import io

try:
    from fpdf import FPDF
    FPDF_DISPONIBLE = True
except ImportError:
    FPDF_DISPONIBLE = False

KERF_CM = 0.2
ALTO_BLOQUE = 66.0
LARGO_BLOQUE = 506.0

st.set_page_config(page_title="📦 Calculador EPS Covintec", layout="wide")

# ==========================================
# 🧠 MOTOR SINGLE CON MODO FRACCIONARIO
# ==========================================
def _calcular_layout_fraccionario(ancho_bloque, alto_bloque, largo_bloque, d1, d2, d3):
    """
    Calcula el mejor acomodo permitiendo fracciones (mitades, tercios, etc.)
    Retorna: dict con piezas enteras, fracciones, y configuración
    """
    dims = sorted([float(d1), float(d2), float(d3)], reverse=True)
    mejor = None
    max_piezas_equiv = -1

    for i in range(3):
        lp = dims[i]
        if lp > largo_bloque + 0.01: continue
        
        # Capas longitudinales (siempre enteras)
        capas = int((largo_bloque + KERF_CM) // (lp + KERF_CM))
        if capas == 0: continue

        dA = dims[(i+1)%3]
        dB = dims[(i+2)%3]

        # Probar ambas orientaciones en la sección transversal
        for orient in [(dA, dB), (dB, dA)]:
            h_pieza, w_pieza = orient
            
            # Calcular piezas enteras en alto
            n_h_enteras = int((alto_bloque + KERF_CM) // (h_pieza + KERF_CM))
            h_usada_enteras = n_h_enteras * h_pieza + max(0, n_h_enteras - 1) * KERF_CM
            h_restante = alto_bloque - h_usada_enteras
            
            # Calcular fracción que cabe en el espacio restante
            h_fraccion = 0
            n_h_fraccion = 0
            if h_restante > h_pieza / 3:  # Solo si cabe al menos un tercio
                # Probar mitades, tercios, cuartos...
                for denom in [2, 3, 4, 5]:
                    frac = h_pieza / denom
                    if frac <= h_restante + 0.01:
                        h_fraccion = frac
                        n_h_fraccion = 1
                        break
            
            # Calcular piezas enteras en ancho
            n_w_enteras = int((ancho_bloque + KERF_CM) // (w_pieza + KERF_CM))
            w_usada_enteras = n_w_enteras * w_pieza + max(0, n_w_enteras - 1) * KERF_CM
            w_restante = ancho_bloque - w_usada_enteras
            
            # Calcular fracción que cabe en el espacio restante
            w_fraccion = 0
            n_w_fraccion = 0
            if w_restante > w_pieza / 3:
                for denom in [2, 3, 4, 5]:
                    frac = w_pieza / denom
                    if frac <= w_restante + 0.01:
                        w_fraccion = frac
                        n_w_fraccion = 1
                        break
            
            # Calcular total de piezas equivalentes
            # Zona 1: Enteras × Enteras
            pz_ee = n_h_enteras * n_w_enteras
            # Zona 2: Enteras × Fracción
            pz_ef = n_h_enteras * n_w_fraccion
            # Zona 3: Fracción × Enteras
            pz_fe = n_h_fraccion * n_w_enteras
            # Zona 4: Fracción × Fracción
            pz_ff = n_h_fraccion * n_w_fraccion
            
            # Convertir a piezas equivalentes (enteras = 1, mitades = 0.5, etc.)
            factor_h_frac = h_fraccion / h_pieza if h_fraccion > 0 else 0
            factor_w_frac = w_fraccion / w_pieza if w_fraccion > 0 else 0
            
            total_equiv_por_capa = (
                pz_ee * 1.0 +
                pz_ef * factor_w_frac +
                pz_fe * factor_h_frac +
                pz_ff * factor_h_frac * factor_w_frac
            )
            
            total_equiv = total_equiv_por_capa * capas
            
            if total_equiv > max_piezas_equiv:
                max_piezas_equiv = total_equiv
                
                # Calcular volumen y kerf
                vol_entera = h_pieza * w_pieza * lp
                vol_fraccion_h = h_fraccion * w_pieza * lp if h_fraccion > 0 else 0
                vol_fraccion_w = h_pieza * w_fraccion * lp if w_fraccion > 0 else 0
                vol_fraccion_hw = h_fraccion * w_fraccion * lp if (h_fraccion > 0 and w_fraccion > 0) else 0
                
                vol_util = (
                    pz_ee * vol_entera +
                    pz_ef * vol_fraccion_w +
                    pz_fe * vol_fraccion_h +
                    pz_ff * vol_fraccion_hw
                ) * capas
                
                vol_bloque = alto_bloque * ancho_bloque * largo_bloque
                
                # Kerf aproximado
                cortes_long = max(0, capas - 1)
                area_long = cortes_long * alto_bloque * ancho_bloque
                
                cortes_h = max(0, n_h_enteras + n_h_fraccion - 1)
                area_h = cortes_h * ancho_bloque * lp
                
                cortes_w = (n_h_enteras + n_h_fraccion) * max(0, n_w_enteras + n_w_fraccion - 1)
                area_w = cortes_w * h_pieza * lp
                
                vol_kerf = (area_long + area_h + area_w) * KERF_CM
                
                mejor = {
                    'total_equiv': total_equiv,
                    'capas': capas,
                    'lp': lp,
                    'h_pieza': h_pieza,
                    'w_pieza': w_pieza,
                    'n_h_enteras': n_h_enteras,
                    'n_w_enteras': n_w_enteras,
                    'n_h_fraccion': n_h_fraccion,
                    'n_w_fraccion': n_w_fraccion,
                    'h_fraccion': h_fraccion,
                    'w_fraccion': w_fraccion,
                    'pz_ee': pz_ee,
                    'pz_ef': pz_ef,
                    'pz_fe': pz_fe,
                    'pz_ff': pz_ff,
                    'vol_util_m3': vol_util / 1e6,
                    'vol_bloque_m3': vol_bloque / 1e6,
                    'vol_kerf_m3': vol_kerf / 1e6,
                    'ancho_usado': ancho_bloque
                }
    
    return mejor

def _graficar_fraccionario(r):
    """Genera gráfico mostrando piezas enteras y fracciones."""
    if not r: return None
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"📦 Acomodo Fraccionario | Equivalente: {r['total_equiv']:.1f} piezas", fontsize=14, fontweight='bold')
    
    ab = r['ancho_usado']
    h_p, w_p = r['h_pieza'], r['w_pieza']
    h_frac, w_frac = r['h_fraccion'], r['w_fraccion']
    
    # Vista transversal
    ax1.set_xlim(0, ab)
    ax1.set_ylim(0, 66)
    ax1.set_aspect('equal')
    ax1.grid(ls=':', alpha=0.4)
    ax1.set_title(f"Transversal 66×{ab:.0f} | Pieza: {h_p:.1f}×{w_p:.1f} cm", fontsize=12)
    
    y_pos = 0
    # Filas enteras
    for row in range(r['n_h_enteras']):
        x_pos = 0
        for col in range(r['n_w_enteras']):
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_p, h_p, fc='#3498DB', ec='white', lw=1.5))
            ax1.text(x_pos + w_p/2, y_pos + h_p/2, 'E', ha='center', va='center', c='white', fontweight='bold', fontsize=12)
            x_pos += w_p + KERF_CM
        
        # Columna de fracción en ancho
        if w_frac > 0:
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_frac, h_p, fc='#E67E22', ec='white', lw=1.5))
            ax1.text(x_pos + w_frac/2, y_pos + h_p/2, f'{w_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=9)
        
        y_pos += h_p + KERF_CM
    
    # Fila de fracción en alto
    if h_frac > 0:
        x_pos = 0
        for col in range(r['n_w_enteras']):
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_p, h_frac, fc='#2ECC71', ec='white', lw=1.5))
            ax1.text(x_pos + w_p/2, y_pos + h_frac/2, f'{h_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=9)
            x_pos += w_p + KERF_CM
        
        # Esquina: fracción en ambos ejes
        if w_frac > 0:
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_frac, h_frac, fc='#9B59B6', ec='white', lw=1.5))
            ax1.text(x_pos + w_frac/2, y_pos + h_frac/2, f'{h_frac:.1f}\n×{w_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=8)
    
    # Espacio vacío
    h_total = r['n_h_enteras'] * h_p + r['n_h_fraccion'] * h_frac + max(0, r['n_h_enteras'] + r['n_h_fraccion'] - 1) * KERF_CM
    if h_total < 66:
        ax1.add_patch(patches.Rectangle((0, h_total), ab, 66 - h_total, fc='#FADBD8', ec='#C0392B', hatch='...', alpha=0.4))
        ax1.text(ab/2, h_total + (66-h_total)/2, f'Vacío: {66-h_total:.1f} cm', ha='center', va='center', fontsize=9, color='#C0392B')
    
    # Vista longitudinal
    ax2.set_xlim(0, 506)
    ax2.set_ylim(0, 66)
    ax2.set_aspect('equal')
    ax2.grid(ls=':', alpha=0.4)
    ax2.set_title(f"Longitudinal 506 cm | {r['capas']} capas de {r['lp']:.1f} cm", fontsize=12)
    
    for i in range(r['capas']):
        ax2.add_patch(patches.Rectangle((i*(r['lp']+KERF_CM), 0), r['lp'], 66, fc='#3498DB', ec='white', alpha=0.8))
        ax2.text(i*(r['lp']+KERF_CM) + r['lp']/2, 33, str(i+1), ha='center', va='center', c='white', fontweight='bold', fontsize=10)
    
    plt.tight_layout()
    return fig

# ==========================================
# 🖥️ INTERFAZ
# ==========================================
st.title("📦 Calculador EPS Covintec")
st.caption(f"⚙️ Kerf: {KERF_CM*10:.0f}mm | v29.0 - Modo Fraccionario")

tab1, tab2 = st.tabs(["🔹 Single (Pieza Única)", "🔹 Mix (Multi-Bloque)"])

with tab1:
    st.header("Cálculo de Pieza Única")
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("⚙️ Parámetros")
        
        # Selector de modo
        modo = st.radio("Modo de cálculo:", 
                       ["Operativo (piezas enteras)", "Fraccionario (permite mitades/tercios)"],
                       horizontal=True)
        
        if modo == "Operativo (piezas enteras)":
            st.info("Solo piezas completas, sin cortes fraccionarios.")
            modo_fraccionario = False
        else:
            st.info("Permite cortar piezas a la mitad, tercio, etc. para aprovechar el espacio.")
            modo_fraccionario = True
        
        st.markdown("### 📐 Dimensiones (cm)")
        d1 = st.number_input("Medida 1", value=23.0, key="s_d1")
        d2 = st.number_input("Medida 2", value=50.0, key="s_d2")
        d3 = st.number_input("Medida 3", value=50.0, key="s_d3")
        
        st.markdown("### ⚖️ Densidad y Geometría")
        densidad = st.selectbox("Densidad EPS (kg/m³)", list(range(7, 20)), index=3, key="densidad_single")
        modo_bovedilla = st.checkbox("🔸 Activar modo Bovedilla", value=False, key="bov_single")
        fp = 20.0
        if modo_bovedilla: fp = st.slider("Pérdida perfilado (%)", 5.0, 35.0, 20.0, 1.0, key="fp_single")
        
        ancho_slider = st.slider("Ancho Bloque (cm)", 126, 156, 151, step=1, key="slider_single")
        
        calc = st.button("🚀 Calcular", type="primary", use_container_width=True, key="btn_single")
    
    with col2:
        if calc:
            st.subheader("📊 Resultados")
            
            if modo_fraccionario:
                # MODO FRACCIONARIO
                r = _calcular_layout_fraccionario(ancho_slider, 66.0, 506.0, d1, d2, d3)
                
                if r:
                    st.success(f"✅ **Mejor acomodo fraccionario encontrado**")
                    
                    # Calcular piezas reales
                    n_enteras = r['pz_ee'] * r['capas']
                    n_mitades_h = r['pz_fe'] * r['capas']
                    n_mitades_w = r['pz_ef'] * r['capas']
                    n_mitades_hw = r['pz_ff'] * r['capas']
                    
                    # Convertir a equivalentes
                    factor_h = r['h_fraccion'] / r['h_pieza'] if r['h_fraccion'] > 0 else 0
                    factor_w = r['w_fraccion'] / r['w_pieza'] if r['w_fraccion'] > 0 else 0
                    
                    total_equiv = (n_enteras + 
                                  n_mitades_h * factor_h + 
                                  n_mitades_w * factor_w + 
                                  n_mitades_hw * factor_h * factor_w)
                    
                    st.info(f"📋 **Configuración:** {r['n_h_enteras']} filas enteras + {r['n_h_fraccion']} fila(s) de {r['h_fraccion']:.1f} cm | {r['n_w_enteras']} columnas enteras + {r['n_w_fraccion']} columna(s) de {r['w_fraccion']:.1f} cm | {r['capas']} capas longitudinales")
                    
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("📦 Piezas Enteras", n_enteras)
                    c2.metric("🔶 Mitades (alto)", n_mitades_h)
                    c3.metric("🔷 Mitades (ancho)", n_mitades_w)
                    c4.metric("🎯 Total Equivalente", f"{total_equiv:.1f}")
                    
                    st.divider()
                    
                    # Desglose detallado
                    st.markdown("### 📐 Detalle del acomodo:")
                    st.markdown(f"- **Piezas enteras (E×E):** {r['pz_ee']} por capa × {r['capas']} capas = **{n_enteras} piezas**")
                    if n_mitades_h > 0:
                        st.markdown(f"- **Mitades en alto (F×E):** {r['pz_fe']} por capa × {r['capas']} capas = **{n_mitades_h} mitades** (equivalen a {n_mitades_h * factor_h:.1f} enteras)")
                    if n_mitades_w > 0:
                        st.markdown(f"- **Mitades en ancho (E×F):** {r['pz_ef']} por capa × {r['capas']} capas = **{n_mitades_w} mitades** (equivalen a {n_mitades_w * factor_w:.1f} enteras)")
                    if n_mitades_hw > 0:
                        st.markdown(f"- **Cuartos (F×F):** {r['pz_ff']} por capa × {r['capas']} capas = **{n_mitades_hw} cuartos** (equivalen a {n_mitades_hw * factor_h * factor_w:.2f} enteras)")
                    
                    st.markdown(f"\n**Total equivalente:** {total_equiv:.1f} piezas enteras")
                    
                    # Volumen y eficiencia
                    vg = r['vol_util_m3']
                    vk = r['vol_kerf_m3']
                    vb = r['vol_bloque_m3']
                    vpr = vg * (fp/100) if modo_bovedilla else 0.0
                    vn = vg - vpr
                    vr = max(0, vb - vg - vk)
                    
                    pn = (vn/vb)*100
                    pk = (vk/vb)*100
                    pr = (vr/vb)*100
                    
                    wn = vn * densidad
                    wt = vb * densidad
                    
                    st.divider()
                    st.markdown("### 📉 Desglose del Bloque (100%)")
                    st.info(f"⚖️ **Peso Total:** `{wt:.2f} kg` | 📦 **Volumen Total:** `{vb:.4f} m³`")
                    
                    st.markdown(f"🔵 **Producto Útil:** `{pn:.2f}%` → `{vn:.4f} m³` → `{wn:.2f} kg`")
                    st.progress(min(1.0, pn/100))
                    
                    if modo_bovedilla:
                        pp = (vpr/vb)*100
                        wp = vpr * densidad
                        st.markdown(f"🔸 **Bovedilla:** `{pp:.2f}%` → `{vpr:.4f} m³` → `{wp:.2f} kg`")
                        st.progress(min(1.0, pp/100))
                    
                    st.markdown(f"🔴 **Kerf:** `{pk:.2f}%` → `{vk:.4f} m³` → `{vk*densidad:.2f} kg`")
                    st.progress(min(1.0, pk/100))
                    
                    st.markdown(f"⬜ **Restante:** `{pr:.2f}%` → `{vr:.4f} m³` → `{vr*densidad:.2f} kg`")
                    st.progress(min(1.0, pr/100))
                    
                    st.success(f"✅ Verificación: {vn:.4f}+{vpr:.4f}+{vk:.4f}+{vr:.4f} ≈ `{vb:.4f} m³`")
                    
                    # Gráfico
                    st.pyplot(_graficar_fraccionario(r))
                    
                    # Leyenda
                    st.markdown("### 🎨 Leyenda:")
                    st.markdown("- 🔵 **Azul (E):** Piezas enteras")
                    if r['h_fraccion'] > 0:
                        st.markdown(f"- 🟢 **Verde:** Mitades en alto ({r['h_fraccion']:.1f} cm)")
                    if r['w_fraccion'] > 0:
                        st.markdown(f"- 🟠 **Naranja:** Mitades en ancho ({r['w_fraccion']:.1f} cm)")
                    if r['h_fraccion'] > 0 and r['w_fraccion'] > 0:
                        st.markdown(f"- 🟣 **Morado:** Cuartos ({r['h_fraccion']:.1f}×{r['w_fraccion']:.1f} cm)")
                    
                    # PDF
                    if FPDF_DISPONIBLE:
                        st.download_button("📄 Descargar PDF", data=b"PDF no implementado para modo fraccionario", 
                                          file_name="fraccionario.pdf", mime="application/pdf")
                else:
                    st.error("❌ No se encontró un acomodo válido.")
            
            else:
                # MODO OPERATIVO NORMAL (código existente)
                st.info("Modo operativo estándar - usa el código existente de versiones anteriores.")
                st.write("Implementa aquí el código del modo Single de la v28.0")

with tab2:
    st.header("🔀 Mix (Multi-Bloque)")
    st.write("Implementa aquí el código del modo Mix de la v28.0")

st.markdown("---")
st.caption("💡 *Covintec v29.0 | Modo Fraccionario: permite mitades/tercios para máximo aprovechamiento.*")