#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📦 CALCULADOR EPS WEB v30.0 - FRACCIONARIO COMPARATIVO
- Tabla comparativa de TODAS las posiciones/orientaciones viables.
- Botón de orientación: Vertical / Horizontal / Todas.
- Fracciones operativas limitadas: Medios(1/2), Cuartos(1/4), Tercios(1/3).
- Prioridad operativa: medios -> cuartos -> tercios.
- Single operativo y Mix intactos.
"""
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import math
import io
import time
from collections import defaultdict
from itertools import permutations
import heapq

try:
    from fpdf import FPDF
    FPDF_DISPONIBLE = True
except ImportError:
    FPDF_DISPONIBLE = False

KERF_CM = 0.2
ALTO_BLOQUE = 66.0
LARGO_BLOQUE = 506.0

st.set_page_config(page_title="📦 Calculador EPS Covintec", layout="wide")

# ============================================================
# 🧠 MOTOR SINGLE OPERATIVO (INTACTO)
# ============================================================
def _calcular_layout(ancho_bloque, alto_bloque, largo_bloque, d1, d2, d3, modo_uniforme=False):
    dims = sorted([float(d1), float(d2), float(d3)], reverse=True)
    mejor, max_piezas = None, -1
    rango_longitudes = range(1) if modo_uniforme else range(3)
    for i in rango_longitudes:
        lp = dims[i]
        if lp > largo_bloque + 0.01: continue
        capas = int((largo_bloque + KERF_CM) // (lp + KERF_CM))
        if capas == 0: continue
        dA, dB = dims[(i+1)%3], dims[(i+2)%3]
        candidatos = []
        if modo_uniforme:
            n_h1 = int((alto_bloque + KERF_CM) // (dA + KERF_CM))
            n_w1 = int((ancho_bloque + KERF_CM) // (dB + KERF_CM))
            if n_h1 > 0 and n_w1 > 0: candidatos.append({"n_h": n_h1, "n_w": n_w1, "h_p": dA, "w_p": dB, "total_capa": n_h1 * n_w1})
            n_h2 = int((alto_bloque + KERF_CM) // (dB + KERF_CM))
            n_w2 = int((ancho_bloque + KERF_CM) // (dA + KERF_CM))
            if n_h2 > 0 and n_w2 > 0: candidatos.append({"n_h": n_h2, "n_w": n_w2, "h_p": dB, "w_p": dA, "total_capa": n_h2 * n_w2})
        else:
            max_a, max_b = int(alto_bloque // dA), int(alto_bloque // dB)
            for n_a in range(max_a + 1):
                for n_b in range(max_b + 1):
                    if n_a == 0 and n_b == 0: continue
                    tf = n_a + n_b
                    hu = n_a * dA + n_b * dB + (tf - 1) * KERF_CM
                    if hu > alto_bloque + 0.001: continue
                    nx_a = int((ancho_bloque + KERF_CM) // (dB + KERF_CM))
                    nx_b = int((ancho_bloque + KERF_CM) // (dA + KERF_CM))
                    total_fila = n_a * nx_a + n_b * nx_b
                    if total_fila > 0:
                        candidatos.append({"n_a": n_a, "nx_a": nx_a, "h_a": dA, "w_a": dB, "n_b": n_b, "nx_b": nx_b,
                                           "h_b": dB, "w_b": dA, "total_filas": tf, "h_usada": hu, "total_capa": total_fila})
        for cfg in candidatos:
            total_final = cfg["total_capa"] * capas
            if total_final > max_piezas:
                max_piezas = total_final
                cl = max(0, capas - 1)
                al = cl * alto_bloque * ancho_bloque
                if modo_uniforme:
                    ch = max(0, cfg["n_h"] - 1); ah = ch * ancho_bloque * lp
                    cv = cfg["n_h"] * max(0, cfg["n_w"] - 1); av = cv * cfg["h_p"] * lp
                else:
                    ch = max(0, cfg["total_filas"] - 1); ah = ch * ancho_bloque * lp
                    av = 0
                    if cfg["n_a"] > 0: av += cfg["n_a"] * max(0, cfg["nx_a"]-1) * cfg["h_a"] * lp
                    if cfg["n_b"] > 0: av += cfg["n_b"] * max(0, cfg["nx_b"]-1) * cfg["h_b"] * lp
                vk = (al + ah + av) * KERF_CM
                vp = d1*d2*d3
                vb = alto_bloque * ancho_bloque * largo_bloque
                mejor = {"total": total_final, "capas": capas, "ps": cfg["total_capa"], "lp": lp,
                         "config_sec": cfg, "ancho_usado": ancho_bloque, "uniforme": modo_uniforme,
                         "vol_bloque_m3": vb/1e6, "vol_kerf_m3": vk/1e6, "vol_gross_m3": (total_final*vp)/1e6}
    return mejor

def _graficar_single(r):
    if not r: return None
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle(f"📦 Plano EPS | Total: {r['total']} pz", fontsize=14, fontweight='bold')
    ab, cfg, uniforme, lp = r['ancho_usado'], r['config_sec'], r['uniforme'], r['lp']
    ax1.set_xlim(0, ab); ax1.set_ylim(0, 66); ax1.set_aspect('equal'); ax1.grid(ls=':', alpha=0.4)
    ax1.set_title(f"Transversal 66×{ab:.0f} | Largo: {lp:.0f}cm", fontsize=12)
    if uniforme:
        n_h, n_w, h_p, w_p = cfg["n_h"], cfg["n_w"], cfg["h_p"], cfg["w_p"]
        for row in range(n_h):
            for col in range(n_w):
                ax1.add_patch(patches.Rectangle((col*(w_p+KERF_CM), row*(h_p+KERF_CM)), w_p, h_p, fc='#3498DB', ec='w', lw=1.5))
        h_total = n_h*h_p + (n_h-1)*KERF_CM
    else:
        y_pos = 0
        for _ in range(cfg["n_a"]):
            for col in range(cfg["nx_a"]):
                ax1.add_patch(patches.Rectangle((col*(cfg["w_a"]+KERF_CM), y_pos), cfg["w_a"], cfg["h_a"], fc='#3498DB', ec='w', lw=1.5))
            y_pos += cfg["h_a"] + KERF_CM
        for _ in range(cfg["n_b"]):
            for col in range(cfg["nx_b"]):
                ax1.add_patch(patches.Rectangle((col*(cfg["w_b"]+KERF_CM), y_pos), cfg["w_b"], cfg["h_b"], fc='#2ECC71', ec='w', lw=1.5))
            y_pos += cfg["h_b"] + KERF_CM
        h_total = cfg["h_usada"]
    if h_total < 66: ax1.add_patch(patches.Rectangle((0, h_total), ab, 66-h_total, fc='#FADBD8', ec='#C0392B', hatch='...', alpha=0.4))
    ax2.set_xlim(0, 506); ax2.set_ylim(0, 66); ax2.set_aspect('equal'); ax2.grid(ls=':', alpha=0.4)
    ax2.set_title(f"Longitudinal 506 cm | {r['capas']} cortes", fontsize=12)
    for i in range(r['capas']):
        ax2.add_patch(patches.Rectangle((i*(lp+KERF_CM), 0), lp, 66, fc='#3498DB', ec='w', alpha=0.8))
        ax2.text(i*(lp+KERF_CM)+lp/2, 33, str(i+1), ha='center', va='center', c='w', fontweight='bold')
    plt.tight_layout(); return fig

# ============================================================
# 🧠 MOTOR SINGLE FRACCIONARIO COMPARATIVO (NUEVO)
# ============================================================
def _mejor_fraccion_operativa(dim, espacio, denominadores):
    """
    De los denominadores activos, retorna la fraccion que mejor llene el espacio
    respetando prioridad operativa: medios(2) -> cuartos(4) -> tercios(3).
    Retorna (valor_fraccion, denominador_usado) o (0, 0).
    """
    if espacio <= 0.5 or not denominadores:
        return 0.0, 0
    # Orden de prioridad operativa fijado por el usuario
    prioridad = [d for d in [2, 4, 3] if d in denominadores]
    for denom in prioridad:
        frac = dim / denom
        if frac <= espacio + 0.01:
            return frac, denom
    return 0.0, 0

def _generar_candidatas_fraccionarias(ancho_bloque, alto_bloque, largo_bloque, d1, d2, d3, denominadores, orientacion_filtro):
    """
    Genera TODAS las configuraciones viables (posicion en largo x orientacion en seccion).
    Cada candidata incluye fracciones operativas y metricas.
    """
    dims = [float(d1), float(d2), float(d3)]
    candidatas = []
    for i in range(3):
        lp = dims[i]
        if lp > largo_bloque + 0.01: continue
        capas = int((largo_bloque + KERF_CM) // (lp + KERF_CM))
        if capas == 0: continue
        dA, dB = dims[(i+1)%3], dims[(i+2)%3]
        # Dos orientaciones en seccion: (alto=dA,ancho=dB) y (alto=dB,ancho=dA)
        for (h_p, w_p) in [(dA, dB), (dB, dA)]:
            # Filtro de orientacion
            orient = "Vertical" if h_p >= w_p else "Horizontal"
            if orientacion_filtro != "Todas" and orientacion_filtro != orient:
                continue
            # Filas enteras + fraccion en ALTO
            n_h = int((alto_bloque + KERF_CM) // (h_p + KERF_CM))
            h_usada = n_h * h_p + max(0, n_h - 1) * KERF_CM
            h_rest = alto_bloque - h_usada - KERF_CM if n_h > 0 else alto_bloque
            h_frac, h_denom = _mejor_fraccion_operativa(h_p, h_rest, denominadores)
            # Columnas enteras + fraccion en ANCHO
            n_w = int((ancho_bloque + KERF_CM) // (w_p + KERF_CM))
            w_usada = n_w * w_p + max(0, n_w - 1) * KERF_CM
            w_rest = ancho_bloque - w_usada - KERF_CM if n_w > 0 else ancho_bloque
            w_frac, w_denom = _mejor_fraccion_operativa(w_p, w_rest, denominadores)
            # Zonas
            pz_ee = n_h * n_w
            pz_ef = n_h * (1 if w_frac > 0 else 0)
            pz_fe = (1 if h_frac > 0 else 0) * n_w
            pz_ff = (1 if h_frac > 0 else 0) * (1 if w_frac > 0 else 0)
            if pz_ee == 0 and pz_ef == 0 and pz_fe == 0:
                continue
            factor_h = (h_frac / h_p) if h_frac > 0 else 0
            factor_w = (w_frac / w_p) if w_frac > 0 else 0
            equiv_capa = pz_ee + pz_ef*factor_w + pz_fe*factor_h + pz_ff*factor_h*factor_w
            total_equiv = equiv_capa * capas
            # Volumen
            vol_entera = h_p * w_p * lp
            vol_ef = h_p * w_frac * lp if w_frac > 0 else 0
            vol_fe = h_frac * w_p * lp if h_frac > 0 else 0
            vol_ff = h_frac * w_frac * lp if (h_frac > 0 and w_frac > 0) else 0
            vol_util = (pz_ee*vol_entera + pz_ef*vol_ef + pz_fe*vol_fe + pz_ff*vol_ff) * capas
            vol_bloque = alto_bloque * ancho_bloque * largo_bloque
            # Kerf
            cl = max(0, capas - 1); al = cl * alto_bloque * ancho_bloque
            n_filas = n_h + (1 if h_frac > 0 else 0)
            n_cols = n_w + (1 if w_frac > 0 else 0)
            ch = max(0, n_filas - 1); ah = ch * ancho_bloque * lp
            cv = n_filas * max(0, n_cols - 1); av = cv * h_p * lp
            vol_kerf = (al + ah + av) * KERF_CM
            eficiencia = (vol_util / vol_bloque * 100) if vol_bloque > 0 else 0
            nombre_denom = {2:'1/2',4:'1/4',3:'1/3',5:'1/5'}
            candidatas.append({
                'total_equiv': total_equiv, 'capas': capas, 'lp': lp,
                'h_pieza': h_p, 'w_pieza': w_p,
                'n_h_enteras': n_h, 'n_w_enteras': n_w,
                'h_frac': h_frac, 'w_frac': w_frac,
                'h_denom': h_denom, 'w_denom': w_denom,
                'pz_ee': pz_ee, 'pz_ef': pz_ef, 'pz_fe': pz_fe, 'pz_ff': pz_ff,
                'n_enteras_total': pz_ee * capas,
                'n_mitades_h': pz_fe * capas,
                'n_mitades_w': pz_ef * capas,
                'n_cuartos': pz_ff * capas,
                'vol_util_m3': vol_util / 1e6,
                'vol_bloque_m3': vol_bloque / 1e6,
                'vol_kerf_m3': vol_kerf / 1e6,
                'ancho_usado': ancho_bloque,
                'total': pz_ee * capas,
                'eficiencia': eficiencia,
                'orient': orient,
                'label': f"Largo={lp:.0f} | Sección {h_p:.1f}×{w_p:.1f} ({orient})"
            })
    candidatas.sort(key=lambda c: c['total_equiv'], reverse=True)
    return candidatas

def _graficar_fraccionario(r):
    if not r: return None
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle(f"📦 Fraccionario | Enteras: {r['n_enteras_total']} | Fracc: {r['n_mitades_h']+r['n_mitades_w']+r['n_cuartos']} | Equiv: {r['total_equiv']:.1f} pz",
                 fontsize=13, fontweight='bold')
    ab = r['ancho_usado']
    h_p, w_p = r['h_pieza'], r['w_pieza']
    h_frac, w_frac = r['h_frac'], r['w_frac']
    ax1.set_xlim(0, ab); ax1.set_ylim(0, 66); ax1.set_aspect('equal'); ax1.grid(ls=':', alpha=0.4)
    ax1.set_title(f"Transversal 66×{ab:.0f} | Largo: {r['lp']:.0f}cm", fontsize=12)
    y_pos = 0
    for row in range(r['n_h_enteras']):
        x_pos = 0
        for col in range(r['n_w_enteras']):
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_p, h_p, fc='#3498DB', ec='w', lw=1.5))
            ax1.text(x_pos + w_p/2, y_pos + h_p/2, f'{w_p:.0f}×{h_p:.0f}', ha='center', va='center', c='white', fontweight='bold', fontsize=9)
            x_pos += w_p + KERF_CM
        if w_frac > 0:
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_frac, h_p, fc='#E67E22', ec='w', lw=1.5))
            ax1.text(x_pos + w_frac/2, y_pos + h_p/2, f'{w_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=8)
        y_pos += h_p + KERF_CM
    if h_frac > 0:
        x_pos = 0
        for col in range(r['n_w_enteras']):
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_p, h_frac, fc='#2ECC71', ec='w', lw=1.5))
            ax1.text(x_pos + w_p/2, y_pos + h_frac/2, f'{w_p:.0f}×{h_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=8)
            x_pos += w_p + KERF_CM
        if w_frac > 0:
            ax1.add_patch(patches.Rectangle((x_pos, y_pos), w_frac, h_frac, fc='#9B59B6', ec='w', lw=1.5))
            ax1.text(x_pos + w_frac/2, y_pos + h_frac/2, f'{h_frac:.1f}\n×{w_frac:.1f}', ha='center', va='center', c='white', fontweight='bold', fontsize=7)
        y_pos += h_frac + KERF_CM
    if y_pos < 66:
        ax1.add_patch(patches.Rectangle((0, y_pos), ab, 66 - y_pos, fc='#FADBD8', ec='#C0392B', hatch='...', alpha=0.4))
        ax1.text(ab/2, y_pos + (66-y_pos)/2, f'Vacío: {66-y_pos:.1f} cm', ha='center', va='center', fontsize=9, color='#C0392B', fontweight='bold')
    ax2.set_xlim(0, 506); ax2.set_ylim(0, 66); ax2.set_aspect('equal'); ax2.grid(ls=':', alpha=0.4)
    ax2.set_title(f"Longitudinal 506 cm | {r['capas']} cortes", fontsize=12)
    lp = r['lp']
    for i in range(r['capas']):
        ax2.add_patch(patches.Rectangle((i*(lp+KERF_CM), 0), lp, 66, fc='#3498DB', ec='w', alpha=0.8))
        ax2.text(i*(lp+KERF_CM)+lp/2, 33, str(i+1), ha='center', va='center', c='w', fontweight='bold')
    plt.tight_layout(); return fig

# ============================================================
# 🔄 MOTOR MIX (INTACTO)
# ============================================================
class Space3D:
    __slots__ = ('x','y','z','w','h','d','vol')
    def __init__(self, x, y, z, w, h, d):
        self.x, self.y, self.z = x, y, z
        self.w, self.h, self.d = w, h, d
        self.vol = w * h * d

def _pieza_cabe_en_bloque(w, h, d, ancho_bloque):
    dp = sorted([w, h, d]); db = sorted([ancho_bloque, ALTO_BLOQUE, LARGO_BLOQUE])
    return all(p <= b + 0.01 for p, b in zip(dp, db))

def _llenar_bloque_mezcla_real(items_pendientes, block_w, block_h, block_d):
    placed = []; counter = 0
    spaces_heap = [(-block_w*block_h*block_d, counter, Space3D(0, 0, 0, block_w, block_h, block_d))]
    counter += 1
    MAX_SPACES = 40; max_iter = 2000
    while spaces_heap and len(placed) < max_iter:
        tipos_disp = [it for it in items_pendientes if it['pendientes'] > 0]
        if not tipos_disp: break
        neg_vol, cnt, space = heapq.heappop(spaces_heap)
        best_item = None; best_orient = None; best_waste = float('inf')
        for item in tipos_disp:
            for orient in set(permutations([item['w'], item['h'], item['d']])):
                pw, ph, pd = orient
                if pw <= space.w + 0.01 and ph <= space.h + 0.01 and pd <= space.d + 0.01:
                    waste = (space.w*space.h*space.d - pw*ph*pd) / (space.w*space.h*space.d)
                    if waste < best_waste:
                        best_waste = waste; best_item = item; best_orient = orient
        if best_item is None: continue
        pw, ph, pd = best_orient
        placed.append({'x': space.x, 'y': space.y, 'z': space.z, 'w': pw, 'h': ph, 'd': pd,
                       'id': best_item['id'], 'color': best_item['color']})
        best_item['pendientes'] -= 1
        if space.w - pw - KERF_CM > 2:
            ns = Space3D(space.x + pw + KERF_CM, space.y, space.z, space.w - pw - KERF_CM, space.h, space.d)
            heapq.heappush(spaces_heap, (-ns.vol, counter, ns)); counter += 1
        if space.h - ph - KERF_CM > 2:
            ns = Space3D(space.x, space.y + ph + KERF_CM, space.z, pw, space.h - ph - KERF_CM, space.d)
            heapq.heappush(spaces_heap, (-ns.vol, counter, ns)); counter += 1
        if space.d - pd - KERF_CM > 2:
            ns = Space3D(space.x, space.y, space.z + pd + KERF_CM, pw, ph, space.d - pd - KERF_CM)
            heapq.heappush(spaces_heap, (-ns.vol, counter, ns)); counter += 1
        if len(spaces_heap) > MAX_SPACES:
            spaces_heap = heapq.nsmallest(MAX_SPACES, spaces_heap)
    return placed

def _distribuir_en_bloques(items_list, block_w, block_h, block_d, progress_callback=None):
    items_pendientes = [{'w': it['w'], 'h': it['h'], 'd': it['d'], 'id': it['id'],
                         'color': it['color'], 'qty': it['qty'], 'pendientes': it['qty']} for it in items_list]
    bloques = []; bloque_num = 1
    total_piezas = sum(it['qty'] for it in items_list); colocadas = 0
    while any(it['pendientes'] > 0 for it in items_pendientes):
        placed = _llenar_bloque_mezcla_real(items_pendientes, block_w, block_h, block_d)
        if not placed: break
        bloques.append({'numero': bloque_num, 'piezas': placed, 'total_piezas': len(placed)})
        colocadas += len(placed); bloque_num += 1
        if progress_callback: progress_callback(colocadas, total_piezas, bloque_num)
        if bloque_num > 100: break
    return bloques

def _vista_frontal(placed, ancho_bloque):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.set_xlim(0, ancho_bloque); ax.set_ylim(0, ALTO_BLOQUE); ax.set_aspect('equal'); ax.grid(ls=':', alpha=0.3)
    ax.set_title("VISTA FRONTAL (Ancho x Alto)", fontsize=12, fontweight='bold')
    for p in placed:
        ax.add_patch(patches.Rectangle((p['x'], p['y']), p['w'], p['h'], fc=p['color'], ec='black', lw=0.5, alpha=0.3))
    for p in [q for q in placed if abs(q['z']) < 0.5]:
        ax.add_patch(patches.Rectangle((p['x'], p['y']), p['w'], p['h'], fc=p['color'], ec='black', lw=1.5, alpha=0.95))
        if p['w'] > 8 and p['h'] > 4:
            ax.text(p['x']+p['w']/2, p['y']+p['h']/2, p['id'], ha='center', va='center', c='white', fontweight='bold', fontsize=9)
    ax.set_xlabel("Ancho (cm)"); ax.set_ylabel("Alto (cm)"); plt.tight_layout(); return fig

def _vista_lateral(placed, ancho_bloque):
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.set_xlim(0, LARGO_BLOQUE); ax.set_ylim(0, ancho_bloque); ax.set_aspect('equal'); ax.grid(ls=':', alpha=0.3)
    ax.set_title("VISTA LATERAL (Largo x Ancho)", fontsize=12, fontweight='bold')
    for p in placed:
        ax.add_patch(patches.Rectangle((p['z'], p['x']), p['d'], p['w'], fc=p['color'], ec='black', lw=0.5, alpha=0.5))
    ax.set_xlabel("Largo (cm)"); ax.set_ylabel("Ancho (cm)"); plt.tight_layout(); return fig

def _vista_longitudinal(placed, ancho_bloque):
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.set_xlim(0, LARGO_BLOQUE); ax.set_ylim(0, ALTO_BLOQUE); ax.set_aspect('equal'); ax.grid(ls=':', alpha=0.3)
    ax.set_title("VISTA LONGITUDINAL (Largo x Alto)", fontsize=12, fontweight='bold')
    for p in placed:
        ax.add_patch(patches.Rectangle((p['z'], p['y']), p['d'], p['h'], fc=p['color'], ec='black', lw=0.5, alpha=0.5))
    ax.set_xlabel("Largo (cm)"); ax.set_ylabel("Alto (cm)"); plt.tight_layout(); return fig

def _tabla_cortes_bloque(placed):
    return {'z': sorted(set(round(p['z'], 1) for p in placed)),
            'y': sorted(set(round(p['y'], 1) for p in placed)),
            'x': sorted(set(round(p['x'], 1) for p in placed))}

def _resumen_tipos(placed):
    r = defaultdict(int)
    for p in placed: r[p['id']] += 1
    return dict(r)

# ============================================================
# 📄 PDFs
# ============================================================
def _fig_to_png(fig, dpi=72):
    buf = io.BytesIO(); fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight'); buf.seek(0); return buf

def _pdf_single_operativo(r, d1, d2, d3, densidad, fp, bov, uni):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=15)
    vg, vk, vb = r['vol_gross_m3'], r['vol_kerf_m3'], r['vol_bloque_m3']
    vpr = vg * (fp/100) if bov else 0.0
    vn, vr = vg - vpr, max(0, vb - vg - vk)
    pn, pp, pk, pr = [(v/vb)*100 for v in [vn, vpr, vk, vr]]
    wn, wp, wk, wr = [(v*densidad) for v in [vn, vpr, vk, vr]]
    wt = vb * densidad
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 22); pdf.cell(0, 15, 'Reporte EPS - Pieza Unica', ln=True, align='C')
    pdf.set_font('Helvetica', '', 13)
    pdf.cell(0, 10, f'Pieza: {d1} x {d2} x {d3} cm', ln=True, align='C')
    pdf.cell(0, 8, f'Bloque: {r["ancho_usado"]:.0f} x {ALTO_BLOQUE:.0f} x {LARGO_BLOQUE:.0f} cm', ln=True, align='C')
    pdf.cell(0, 8, f'Modo: {"Operativo" if uni else "Matematico"}', ln=True, align='C'); pdf.ln(5)
    pdf.set_font('Helvetica', 'B', 14); pdf.cell(0, 10, 'RESUMEN', ln=True)
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 7, f'Total piezas: {r["total"]} | Capas: {r["capas"]} | Pz/capa: {r["ps"]}', ln=True)
    pdf.cell(0, 7, f'Eficiencia: {(vg/vb)*100:.2f}% | Peso: {wt:.2f} kg', ln=True); pdf.ln(5)
    fig = _graficar_single(r); pdf.image(_fig_to_png(fig, dpi=100), x=10, w=190); plt.close(fig)
    pdf.add_page(); pdf.set_font('Helvetica', 'B', 16); pdf.cell(0, 10, 'DESGLOSE DEL BLOQUE (100%)', ln=True); pdf.ln(3)
    col_w = [50, 25, 35, 35, 35]
    for i, h in enumerate(['Concepto', '%', 'Volumen (m3)', 'Peso (kg)', 'Desc']): pdf.cell(col_w[i], 7, h, border=1, align='C')
    pdf.ln(); pdf.set_font('Helvetica', '', 9)
    filas = [('Producto Neto', pn, vn, wn, 'Piezas utiles'), ('Kerf (Hilo)', pk, vk, wk, 'Desgaste hilo'), ('Restante Fisico', pr, vr, wr, 'Residuo')]
    if bov: filas.insert(1, ('Perfilado Bovedilla', pp, vpr, wp, 'CNC'))
    for c, pct, vol, peso, desc in filas:
        pdf.cell(col_w[0], 6, c, border=1); pdf.cell(col_w[1], 6, f'{pct:.2f}%', border=1, align='C')
        pdf.cell(col_w[2], 6, f'{vol:.4f}', border=1, align='C'); pdf.cell(col_w[3], 6, f'{peso:.2f}', border=1, align='C')
        pdf.cell(col_w[4], 6, desc, border=1); pdf.ln()
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()

def _pdf_single_fraccionario(r, d1, d2, d3, densidad, fp, bov):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=15)
    vg, vk, vb = r['vol_util_m3'], r['vol_kerf_m3'], r['vol_bloque_m3']
    vpr = vg * (fp/100) if bov else 0.0
    vn, vr = vg - vpr, max(0, vb - vg - vk)
    pn, pp, pk, pr = [(v/vb)*100 for v in [vn, vpr, vk, vr]]
    wn, wp, wk, wr = [(v*densidad) for v in [vn, vpr, vk, vr]]
    wt = vb * densidad
    nombre = {2:'1/2 (medio)',4:'1/4 (cuarto)',3:'1/3 (tercio)',0:'-'}
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 22); pdf.cell(0, 15, 'Reporte EPS - Acomodo Fraccionario', ln=True, align='C')
    pdf.set_font('Helvetica', '', 13)
    pdf.cell(0, 10, f'Pieza: {d1} x {d2} x {d3} cm', ln=True, align='C')
    pdf.cell(0, 8, f'Bloque: {r["ancho_usado"]:.0f} x {ALTO_BLOQUE:.0f} x {LARGO_BLOQUE:.0f} cm', ln=True, align='C')
    pdf.cell(0, 8, f'Posicion: {r["label"]}', ln=True, align='C'); pdf.ln(5)
    pdf.set_font('Helvetica', 'B', 14); pdf.cell(0, 10, 'CONFIGURACION', ln=True)
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 7, f'Filas enteras: {r["n_h_enteras"]} | Columnas enteras: {r["n_w_enteras"]} | Capas: {r["capas"]}', ln=True)
    if r['h_frac'] > 0: pdf.cell(0, 7, f'Fila fraccionaria alto: {r["h_frac"]:.1f} cm ({nombre.get(r["h_denom"],"-")})', ln=True)
    if r['w_frac'] > 0: pdf.cell(0, 7, f'Columna fraccionaria ancho: {r["w_frac"]:.1f} cm ({nombre.get(r["w_denom"],"-")})', ln=True)
    pdf.ln(5)
    pdf.set_font('Helvetica', 'B', 14); pdf.cell(0, 10, 'RESULTADO', ln=True)
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 7, f'Piezas ENTERAS: {r["n_enteras_total"]}', ln=True)
    if r['n_mitades_h'] > 0: pdf.cell(0, 7, f'Fracciones alto: {r["n_mitades_h"]} piezas de {r["h_frac"]:.1f} cm', ln=True)
    if r['n_mitades_w'] > 0: pdf.cell(0, 7, f'Fracciones ancho: {r["n_mitades_w"]} piezas de {r["w_frac"]:.1f} cm', ln=True)
    if r['n_cuartos'] > 0: pdf.cell(0, 7, f'Esquinas: {r["n_cuartos"]} piezas de {r["h_frac"]:.1f}x{r["w_frac"]:.1f} cm', ln=True)
    pdf.cell(0, 7, f'TOTAL EQUIVALENTE: {r["total_equiv"]:.1f} piezas', ln=True)
    pdf.cell(0, 7, f'Peso neto: {wn:.2f} kg | Eficiencia: {pn:.2f}%', ln=True); pdf.ln(5)
    fig = _graficar_fraccionario(r); pdf.image(_fig_to_png(fig, dpi=100), x=10, w=190); plt.close(fig)
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()

def _pdf_bloque_unico(bloque, ancho, densidad):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=10)
    vol_b = sum(p['w']*p['h']*p['d'] for p in bloque['piezas']) / 1e6
    vol_bloque = ancho * ALTO_BLOQUE * LARGO_BLOQUE / 1e6
    ef = (vol_b / vol_bloque * 100) if vol_bloque > 0 else 0
    resumen = _resumen_tipos(bloque['piezas']); cortes = _tabla_cortes_bloque(bloque['piezas'])
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 18); pdf.cell(0, 10, f'PLANOS DE CORTE - BLOQUE {bloque["numero"]}', ln=True, align='C')
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 7, f'Bloque: {ancho} x {ALTO_BLOQUE} x {LARGO_BLOQUE} cm', ln=True, align='C')
    pdf.cell(0, 7, f'Piezas: {bloque["total_piezas"]} | Eficiencia: {ef:.2f}% | Peso: {vol_b*densidad:.2f} kg', ln=True, align='C')
    pdf.ln(3); pdf.set_font('Helvetica', 'B', 12); pdf.cell(0, 7, 'Piezas por tipo:', ln=True)
    pdf.set_font('Helvetica', '', 10); pdf.cell(0, 6, ' | '.join([f'{k}: {v}' for k, v in resumen.items()]), ln=True); pdf.ln(2)
    for fn in [_vista_frontal, _vista_lateral, _vista_longitudinal]:
        fig = fn(bloque['piezas'], ancho); pdf.image(_fig_to_png(fig, dpi=72), x=15, w=180); plt.close(fig)
    pdf.add_page(); pdf.set_font('Helvetica', 'B', 16); pdf.cell(0, 10, 'TABLA DE POSICIONES DE CORTE', ln=True, align='C'); pdf.ln(3)
    for titulo, lst in [('CORTES TRANSVERSALES (Z)', cortes['z']), ('CORTES HORIZONTALES (Y)', cortes['y']), ('CORTES VERTICALES (X)', cortes['x'])]:
        pdf.set_font('Helvetica', 'B', 12); pdf.cell(0, 7, f'{titulo} - {len(lst)} cortes', ln=True)
        pdf.set_font('Helvetica', '', 9)
        for i in range(0, len(lst), 6):
            for c in lst[i:i+6]: pdf.cell(30, 6, f'{c:.1f} cm', border=1, align='C')
            pdf.ln()
        pdf.ln(3)
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()

def _pdf_consolidado(bloques, ancho, densidad, total_ped, total_col, vol_total):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=15)
    vol_bloque_unit = ancho * ALTO_BLOQUE * LARGO_BLOQUE / 1e6
    ef_global = (vol_total / (len(bloques)*vol_bloque_unit) * 100) if len(bloques) > 0 else 0
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 20); pdf.cell(0, 15, 'RESUMEN CONSOLIDADO EPS', ln=True, align='C')
    pdf.set_font('Helvetica', '', 12)
    pdf.cell(0, 8, f'Bloque unitario: {ancho} x {ALTO_BLOQUE} x {LARGO_BLOQUE} cm', ln=True, align='C')
    pdf.cell(0, 8, f'Kerf: {KERF_CM*10:.0f} mm | Densidad: {densidad} kg/m3', ln=True, align='C'); pdf.ln(5)
    pdf.set_font('Helvetica', 'B', 13); pdf.cell(0, 8, 'TOTALES GLOBALES:', ln=True)
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 7, f'  Bloques: {len(bloques)}', ln=True)
    pdf.cell(0, 7, f'  Piezas: {total_col} de {total_ped}', ln=True)
    pdf.cell(0, 7, f'  Eficiencia global: {ef_global:.2f}%', ln=True)
    pdf.cell(0, 7, f'  Volumen util: {vol_total:.4f} m3', ln=True)
    pdf.cell(0, 7, f'  Peso neto: {vol_total*densidad:.2f} kg', ln=True)
    pdf.add_page(); pdf.set_font('Helvetica', 'B', 16); pdf.cell(0, 10, 'DETALLE POR BLOQUE', ln=True, align='C'); pdf.ln(3)
    col_w = [15, 20, 30, 30, 50, 30]
    for i, h in enumerate(['Bloque', 'Piezas', 'Volumen (m3)', 'Eficiencia', 'Tipos', 'Peso (kg)']): pdf.cell(col_w[i], 7, h, border=1, align='C')
    pdf.ln(); pdf.set_font('Helvetica', '', 8)
    for b in bloques:
        vol_b = sum(p['w']*p['h']*p['d'] for p in b['piezas']) / 1e6
        ef_b = (vol_b / vol_bloque_unit * 100) if vol_bloque_unit > 0 else 0
        resumen = _resumen_tipos(b['piezas'])
        tipos_str = ', '.join([f'{k}:{v}' for k, v in resumen.items()])[:35]
        row = [str(b['numero']), str(b['total_piezas']), f'{vol_b:.4f}', f'{ef_b:.1f}%', tipos_str, f'{vol_b*densidad:.2f}']
        for j, val in enumerate(row): pdf.cell(col_w[j], 5, val, border=1, align='C')
        pdf.ln()
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()

# ============================================================
# 🖥️ INTERFAZ
# ============================================================
st.title("📦 Calculador EPS Covintec")
st.caption(f"⚙️ Kerf: {KERF_CM*10:.0f}mm | v30.0 - Fraccionario comparativo")

if not FPDF_DISPONIBLE:
    st.warning("⚠️ **fpdf2 no está instalado.** Agrega `fpdf2` a `requirements.txt`.")

tab1, tab2 = st.tabs(["🔹 Single (Pieza Única)", "🔹 Mix (Multi-Bloque)"])

with tab1:
    st.header("Cálculo de Pieza Única")
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("⚙️ Parámetros")
        modo = st.radio("Modo de cálculo:", ["Operativo (piezas enteras)", "Fraccionario (comparativo)"],
                        horizontal=True, key="radio_modo_single")
        modo_fracc = "Fraccionario" in modo

        st.markdown("### 📐 Dimensiones (cm)")
        d1 = st.number_input("Medida 1", value=23.0, step=0.5, format="%.2f", key="s_d1")
        d2 = st.number_input("Medida 2", value=50.0, step=0.5, format="%.2f", key="s_d2")
        d3 = st.number_input("Medida 3", value=50.0, step=0.5, format="%.2f", key="s_d3")

        st.markdown("### ⚖️ Densidad y Geometría")
        densidad = st.selectbox("Densidad EPS (kg/m³)", list(range(7, 20)), index=3, key="densidad_single")
        modo_bovedilla = st.checkbox("🔸 Activar modo Bovedilla", value=False, key="bov_single")
        fp = 20.0
        if modo_bovedilla: fp = st.slider("Pérdida perfilado (%)", 5.0, 35.0, 20.0, 1.0, key="fp_single")

        if modo_fracc:
            ancho_slider = st.slider("Ancho Bloque (cm)", 126, 156, 151, step=1, key="slider_single")
            st.markdown("### 🔧 Opciones Fraccionarias")
            orientacion_filtro = st.radio("Orientación en sección:", ["Todas", "Vertical", "Horizontal"],
                                          horizontal=True, key="radio_orient",
                                          help="Vertical=dimensión mayor en alto(66). Horizontal=dimensión mayor en ancho.")
            st.caption("Fracciones operativas permitidas:")
            den_set = set()
            if st.checkbox("Medios (1/2)", value=True, key="cb_den2"): den_set.add(2)
            if st.checkbox("Cuartos (1/4)", value=True, key="cb_den4"): den_set.add(4)
            if st.checkbox("Tercios (1/3)", value=True, key="cb_den3"): den_set.add(3)
            denominadores = den_set
        else:
            modo_optimo = st.checkbox("🔍 Calcular Ancho Óptimo (126-156)", value=False, key="opt_single")
            if modo_optimo:
                ancho_slider = 130
            else:
                ancho_slider = st.slider("Ancho Bloque (cm)", 126, 156, 126, step=1, key="slider_single")
            modo_uniforme = st.checkbox("✅ Acomodo Operativo (Largo Estándar)", value=True, key="uni_single")

        calc = st.button("🚀 Calcular", type="primary", use_container_width=True, key="btn_single")

    with col2:
        if calc:
            st.subheader("📊 Resultados")

            if modo_fracc:
                # ============ FRACCIONARIO COMPARATIVO ============
                candidatas = _generar_candidatas_fraccionarias(ancho_slider, 66.0, 506.0, d1, d2, d3, denominadores, orientacion_filtro)
                if not candidatas:
                    st.error("❌ No se encontró ninguna posición válida con esas opciones.")
                else:
                    st.success(f"✅ Se evaluaron **{len(candidatas)} posiciones** viables. Elige la mejor para tu operación.")

                    # Tabla comparativa
                    st.markdown("### 🏆 Comparativa de posiciones")
                    tabla = []
                    for idx, c in enumerate(candidatas):
                        n_fracc = c['n_mitades_h'] + c['n_mitades_w'] + c['n_cuartos']
                        tabla.append({
                            'Opción': idx + 1,
                            'Posición': c['label'],
                            'Ent/capa': c['pz_ee'],
                            'Frac alto': f"{c['n_mitades_h']}×{c['h_frac']:.1f}" if c['h_frac'] > 0 else '-',
                            'Frac ancho': f"{c['n_mitades_w']}×{c['w_frac']:.1f}" if c['w_frac'] > 0 else '-',
                            'Esquinas': c['n_cuartos'] if c['n_cuartos'] > 0 else '-',
                            'Total equiv': round(c['total_equiv'], 2),
                            'Ef. %': round(c['eficiencia'], 2)
                        })
                    st.dataframe(tabla, use_container_width=True, hide_index=True)

                    # Selector de posición
                    nombres = [f"Opción {i+1}: {c['label']} → {c['total_equiv']:.1f} equiv ({c['eficiencia']:.1f}%)" for i, c in enumerate(candidatas)]
                    sel = st.selectbox("Selecciona la posición a usar:", range(len(candidatas)),
                                       format_func=lambda i: nombres[i], key="sel_posicion", index=0)
                    r = candidatas[sel]

                    st.info(f"📋 **Elegida:** {r['label']} | {r['n_enteras_total']} enteras + "
                            f"{r['n_mitades_h']} frac-alto + {r['n_mitades_w']} frac-ancho + {r['n_cuartos']} esquinas "
                            f"= **{r['total_equiv']:.1f} equivalentes**")

                    # Métricas
                    vg, vk, vb = r['vol_util_m3'], r['vol_kerf_m3'], r['vol_bloque_m3']
                    vpr = vg * (fp/100) if modo_bovedilla else 0.0
                    vn, vr = vg - vpr, max(0, vb - vg - vk)
                    pn, pp, pk, pr = [(v/vb)*100 for v in [vn, vpr, vk, vr]]
                    wn, wp, wk, wr = [(v*densidad) for v in [vn, vpr, vk, vr]]
                    wt = vb * densidad

                    c1, c2, c3 = st.columns(3)
                    c1.metric("📦 Enteras", r['n_enteras_total'])
                    c2.metric("🎯 Total equiv.", f"{r['total_equiv']:.1f}")
                    c3.metric("🧱 Peso Neto", f"{wn:.2f} kg")

                    st.divider()
                    st.subheader("📉 Desglose del Bloque (100%)")
                    st.info(f"⚖️ **Peso Total:** `{wt:.2f} kg` | 📦 **Volumen Total:** `{vb:.4f} m³`")
                    st.markdown(f"🔵 **Producto Final (Neto):** `{pn:.2f}%` → `{vn:.4f} m³` → `{wn:.2f} kg`")
                    st.progress(min(1.0, pn/100))
                    if modo_bovedilla:
                        st.markdown(f"🔸 **Perfilado Bovedilla:** `{pp:.2f}%` → `{vpr:.4f} m³` → `{wp:.2f} kg`")
                        st.progress(min(1.0, pp/100))
                    st.markdown(f"🔴 **Kerf (Hilo):** `{pk:.2f}%` → `{vk:.4f} m³` → `{wk:.2f} kg`")
                    st.progress(min(1.0, pk/100))
                    st.markdown(f"⬜ **Restante Físico:** `{pr:.2f}%` → `{vr:.4f} m³` → `{wr:.2f} kg`")
                    st.progress(min(1.0, pr/100))
                    st.success(f"✅ **Verificación:** {vn:.4f}+{vpr:.4f}+{vk:.4f}+{vr:.4f} ≈ `{vb:.4f} m³`")

                    st.pyplot(_graficar_fraccionario(r))

                    st.markdown("### 🎨 Leyenda:")
                    st.markdown("- 🔵 **Azul:** Piezas enteras")
                    if r['h_frac'] > 0: st.markdown(f"- 🟢 **Verde:** Fracción en alto ({r['h_frac']:.1f} cm = 1/{r['h_denom']})")
                    if r['w_frac'] > 0: st.markdown(f"- 🟠 **Naranja:** Fracción en ancho ({r['w_frac']:.1f} cm = 1/{r['w_denom']})")
                    if r['n_cuartos'] > 0: st.markdown(f"- 🟣 **Morado:** Esquina ({r['h_frac']:.1f}×{r['w_frac']:.1f} cm)")

                    if FPDF_DISPONIBLE:
                        pdf_bytes = _pdf_single_fraccionario(r, d1, d2, d3, densidad, fp, modo_bovedilla)
                        st.download_button("📄 Descargar PDF (Fraccionario)", data=pdf_bytes,
                                          file_name=f"fraccionario_{int(d1)}x{int(d2)}.pdf",
                                          mime="application/pdf", use_container_width=True, key="dl_fracc")

            else:
                # ============ MODO OPERATIVO (INTACTO) ============
                ancho_final = ancho_slider
                if modo_optimo:
                    mejor_ef, mejor_a = -1, 126
                    for a in range(126, 157):
                        rr = _calcular_layout(a, 66.0, 506.0, d1, d2, d3, modo_uniforme)
                        if rr and rr['vol_gross_m3']/rr['vol_bloque_m3'] > mejor_ef:
                            mejor_ef, mejor_a = rr['vol_gross_m3']/rr['vol_bloque_m3'], a
                    ancho_final = mejor_a
                    st.success(f"✅ **Ancho Óptimo:** {ancho_final} cm (Eficiencia: {mejor_ef*100:.2f}%)")
                r = _calcular_layout(ancho_final, 66.0, 506.0, d1, d2, d3, modo_uniforme)
                if r:
                    vg, vk, vb = r['vol_gross_m3'], r['vol_kerf_m3'], r['vol_bloque_m3']
                    vpr = vg * (fp/100) if modo_bovedilla else 0.0
                    vn, vr = vg - vpr, max(0, vb - vg - vk)
                    pn, pp, pk, pr = [(v/vb)*100 for v in [vn, vpr, vk, vr]]
                    wn, wp, wk, wr = [(v*densidad) for v in [vn, vpr, vk, vr]]
                    wt = vb * densidad
                    st.info(f"📋 **Estrategia:** {'Operativo' if modo_uniforme else 'Matemático'} | **Largo:** `{r['lp']:.0f} cm`")
                    c1, c2, c3 = st.columns(3)
                    c1.metric("📦 Total Piezas", r['total']); c2.metric("📈 Eficiencia", f"{(vg/vb)*100:.2f}%"); c3.metric("🧱 Peso Neto", f"{wn:.2f} kg")
                    st.divider(); st.subheader("📉 Desglose del Bloque (100%)")
                    st.info(f"⚖️ **Peso Total:** `{wt:.2f} kg` | 📦 **Volumen Total:** `{vb:.4f} m³`")
                    st.markdown(f"🔵 **Producto Final (Neto):** `{pn:.2f}%` → `{vn:.4f} m³` → `{wn:.2f} kg`"); st.progress(min(1.0, pn/100))
                    if modo_bovedilla:
                        st.markdown(f"🔸 **Perfilado Bovedilla:** `{pp:.2f}%` → `{vpr:.4f} m³` → `{wp:.2f} kg`"); st.progress(min(1.0, pp/100))
                    st.markdown(f"🔴 **Kerf (Hilo):** `{pk:.2f}%` → `{vk:.4f} m³` → `{wk:.2f} kg`"); st.progress(min(1.0, pk/100))
                    st.markdown(f"⬜ **Restante Físico:** `{pr:.2f}%` → `{vr:.4f} m³` → `{wr:.2f} kg`"); st.progress(min(1.0, pr/100))
                    st.success(f"✅ **Verificación:** {vn:.4f}+{vpr:.4f}+{vk:.4f}+{vr:.4f} ≈ `{vb:.4f} m³`")
                    st.pyplot(_graficar_single(r))
                    if FPDF_DISPONIBLE:
                        pdf_bytes = _pdf_single_operativo(r, d1, d2, d3, densidad, fp, modo_bovedilla, modo_uniforme)
                        st.download_button("📄 Descargar PDF (Single)", data=pdf_bytes,
                                          file_name=f"single_{int(d1)}x{int(d2)}.pdf",
                                          mime="application/pdf", use_container_width=True, key="dl_single")
                else:
                    st.error("❌ No cabe en el bloque.")

with tab2:
    st.header("🔀 Empaquetado 3D Multi-Bloque")
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("⚙️ Configuración")
        ancho_mix = st.slider("Ancho Bloque (cm)", 126, 156, 126, step=1, key="slider_mix")
        densidad_mix = st.selectbox("Densidad (kg/m³)", list(range(7, 20)), index=3, key="densidad_mix")
        st.markdown("### 📋 Lista de Pedidos")
        default_prod = [
            {'id':'Grande','w':25.0,'h':40.0,'d':40.0,'qty':1000,'color':'#3498DB'},
            {'id':'Larga1','w':2.5,'h':122.0,'d':244.0,'qty':1000,'color':'#E74C3C'},
            {'id':'Larga2','w':2.5,'h':122.0,'d':122.0,'qty':200,'color':'#F39C12'}
        ]
        if 'prod_mix' not in st.session_state:
            st.session_state['prod_mix'] = default_prod
        edited_df = st.data_editor(
            st.session_state['prod_mix'],
            column_config={
                "id": st.column_config.TextColumn("ID", width="small"),
                "w": st.column_config.NumberColumn("Dim1 (cm)", format="%.2f", step=0.5, width="small"),
                "h": st.column_config.NumberColumn("Dim2 (cm)", format="%.2f", step=0.5, width="small"),
                "d": st.column_config.NumberColumn("Dim3 (cm)", format="%.1f", step=0.5, width="small"),
                "qty": st.column_config.NumberColumn("Cant.", format="%d", step=1, width="small"),
                "color": st.column_config.TextColumn("Color", width="small")
            },
            hide_index=True, num_rows="dynamic", use_container_width=True, key="editor_mix_3d"
        )
        if edited_df != st.session_state['prod_mix']:
            st.session_state['prod_mix'] = edited_df
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("➕ Agregar", use_container_width=True, key="btn_add_3d"):
                st.session_state['prod_mix'].append({'id': f'N{len(st.session_state["prod_mix"])+1}', 'w': 0.0, 'h': 0.0, 'd': 0.0, 'qty': 1, 'color': '#808080'})
                st.rerun()
        with col_btn2:
            if st.button("🗑️ Limpiar", use_container_width=True, key="btn_clear_3d"):
                st.session_state['prod_mix'] = []
                st.rerun()
        calc_mix = st.button("🚀 Distribuir en Bloques", type="primary", use_container_width=True, key="btn_mix_3d")
        if calc_mix:
            st.session_state['mix_3d_calculado'] = True
    with col2:
        if st.session_state.get('mix_3d_calculado', False):
            st.subheader("📊 Resultados Multi-Bloque")
            items_list = []; total_pedidas = 0; vol_total_sol = 0
            for row in st.session_state['prod_mix']:
                try:
                    w, h, d = float(row['w']), float(row['h']), float(row['d']); qty = int(row['qty'])
                except: continue
                if qty <= 0 or w <= 0 or h <= 0 or d <= 0: continue
                if not _pieza_cabe_en_bloque(w, h, d, ancho_mix):
                    st.error(f"❌ {row['id']} no cabe en {ancho_mix}x{ALTO_BLOQUE}x{LARGO_BLOQUE}"); continue
                items_list.append({'w': w, 'h': h, 'd': d, 'id': row['id'], 'color': row['color'], 'qty': qty})
                total_pedidas += qty; vol_total_sol += w * h * d * qty
            if not items_list:
                st.warning("⚠️ No hay piezas válidas."); st.stop()
            vol_bloque_unit = ancho_mix * ALTO_BLOQUE * LARGO_BLOQUE
            est = math.ceil(vol_total_sol / (vol_bloque_unit * 0.85))
            st.info(f"📐 Estimación: ~{est} bloques")
            progress_bar = st.progress(0, text="Empaquetando..."); t0 = time.time()
            def prog(coloc, total, num_b):
                progress_bar.progress(min(1.0, coloc/total), text=f"Bloque {num_b} | {coloc}/{total} piezas")
            bloques, _ = _distribuir_en_bloques(items_list, ancho_mix, ALTO_BLOQUE, LARGO_BLOQUE, prog)
            progress_bar.progress(1.0, text="✅ Completado!")
            total_colocadas = sum(b['total_piezas'] for b in bloques)
            vol_total_col = sum(sum(p['w']*p['h']*p['d'] for p in b['piezas']) for b in bloques) / 1e6
            vol_total_bloques = len(bloques) * vol_bloque_unit / 1e6
            ef_global = (vol_total_col / vol_total_bloques * 100) if vol_total_bloques > 0 else 0
            st.success(f"✅ **{time.time()-t0:.1f} seg** | {total_colocadas}/{total_pedidas} piezas en **{len(bloques)} bloques** | Eficiencia: {ef_global:.2f}%")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("🧱 Bloques", len(bloques)); c2.metric("📦 Piezas", total_colocadas)
            c3.metric("📈 Eficiencia", f"{ef_global:.2f}%"); c4.metric("🧱 Peso", f"{vol_total_col * densidad_mix:.2f} kg")
            st.markdown("#### 📦 Detalle por tipo:")
            for item in items_list:
                col = sum(1 for b in bloques for p in b['piezas'] if p['id'] == item['id'])
                (st.success if col == item['qty'] else st.warning)(f"**{item['id']}** ({item['w']}x{item['h']}x{item['d']}): {col} de {item['qty']}")
            if FPDF_DISPONIBLE:
                st.divider(); st.subheader("📄 Reportes PDF")
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    if st.button("🚀 PDF Consolidado", use_container_width=True, key="btn_pdf_cons"):
                        with st.spinner("Generando..."):
                            pb = _pdf_consolidado(bloques, ancho_mix, densidad_mix, total_pedidas, total_colocadas, vol_total_col)
                        st.download_button("📥 Descargar", data=pb, file_name=f"consolidado_{len(bloques)}bloques.pdf",
                                          mime="application/pdf", use_container_width=True, key="dl_cons")
                with col_p2:
                    if st.button("🚀 PDF Todos los Bloques", use_container_width=True, key="btn_pdf_all"):
                        with st.spinner("Generando..."):
                            pdf_all = FPDF(orientation='P', unit='mm', format='A4'); pdf_all.set_auto_page_break(auto=True, margin=10)
                            for b in bloques:
                                pdf_all.add_page()
                                vol_b = sum(p['w']*p['h']*p['d'] for p in b['piezas']) / 1e6
                                vol_bloq = ancho_mix * ALTO_BLOQUE * LARGO_BLOQUE / 1e6
                                ef_b = (vol_b/vol_bloq*100) if vol_bloq > 0 else 0
                                resumen = _resumen_tipos(b['piezas']); cortes = _tabla_cortes_bloque(b['piezas'])
                                pdf_all.set_font('Helvetica', 'B', 16); pdf_all.cell(0, 10, f'BLOQUE {b["numero"]} - {b["total_piezas"]} piezas', ln=True, align='C')
                                pdf_all.set_font('Helvetica', '', 10)
                                pdf_all.cell(0, 6, f'Eficiencia: {ef_b:.2f}% | Peso: {vol_b*densidad_mix:.2f} kg | Tipos: ' + ', '.join([f'{k}:{v}' for k,v in resumen.items()]), ln=True)
                                for fn in [_vista_frontal, _vista_lateral, _vista_longitudinal]:
                                    fig = fn(b['piezas'], ancho_mix); pdf_all.image(_fig_to_png(fig, dpi=72), x=15, w=180); plt.close(fig)
                                pdf_all.set_font('Helvetica', '', 8)
                                pdf_all.cell(0, 5, f'Cortes Z: {len(cortes["z"])} | Y: {len(cortes["y"])} | X: {len(cortes["x"])}', ln=True)
                                pos_str = ', '.join([f'{c:.1f}' for c in cortes['z'][:20]])
                                pdf_all.cell(0, 5, f'Posiciones Z: {pos_str}{"..." if len(cortes["z"])>20 else ""}', ln=True)
                            pb = io.BytesIO(); pdf_all.output(pb)
                        st.download_button("📥 Descargar", data=pb.getvalue(), file_name=f"todos_bloques_{len(bloques)}.pdf",
                                          mime="application/pdf", use_container_width=True, key="dl_all")
            st.divider(); st.subheader("🔍 Ver detalle por bloque")
            nombres = [f"Bloque {b['numero']} ({b['total_piezas']} pz)" for b in bloques]
            sel = st.selectbox("Elige bloque:", range(len(bloques)), format_func=lambda i: nombres[i], key="sel_bloque_v30")
            bloque = bloques[sel]; vol_b = sum(p['w']*p['h']*p['d'] for p in bloque['piezas']) / 1e6
            st.info(f"📋 **Bloque {bloque['numero']}**: {bloque['total_piezas']} piezas | Peso: {vol_b*densidad_mix:.2f} kg")
            st.subheader("📐 Vista FRONTAL"); st.pyplot(_vista_frontal(bloque['piezas'], ancho_mix))
            st.subheader("📐 Vista LATERAL"); st.pyplot(_vista_lateral(bloque['piezas'], ancho_mix))
            st.subheader("📐 Vista LONGITUDINAL"); st.pyplot(_vista_longitudinal(bloque['piezas'], ancho_mix))
            if FPDF_DISPONIBLE:
                pb = _pdf_bloque_unico(bloque, ancho_mix, densidad_mix)
                st.download_button(f"📄 Descargar PDF de este bloque", data=pb, file_name=f"bloque_{bloque['numero']}_planos.pdf",
                                  mime="application/pdf", use_container_width=True, key=f"dl_b_{bloque['numero']}")

st.markdown("---")
st.caption("💡 *Covintec v30.0 | Fraccionario comparativo: evalúa todas las posiciones con fracciones operativas (medios/cuartos/tercios).*")