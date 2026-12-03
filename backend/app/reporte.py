"""Reporte PDF de un escenario (RF12): mapa, parámetros e indicadores."""
# Genera el PDF en memoria (sin escribir archivos): primero dibuja el mapa con matplotlib como PNG
# y luego arma el documento con ReportLab (título, mapa, tabla de indicadores y parámetros).
from __future__ import annotations

import io  # BytesIO: un "archivo" en memoria

import matplotlib
matplotlib.use("Agg")  # modo sin ventanas: dibuja a imagen, necesario en un servidor
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.lib.styles import getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

from .motor.red import RedVial  # noqa: E402

# Nombre legible de cada indicador para la tabla del PDF
NOMBRES = {"longitud_km": "Longitud de la red (km)", "distancia_media_km": "Distancia media entre puntos (km)",
           "tolerancia_fallas": "Tolerancia a fallas (0 a 1)", "cobertura_pct": "Cobertura a 500 m (%)",
           "costo_relativo": "Longitud / árbol mínimo", "eficiencia_relativa": "Distancia media / red completa",
           "num_aristas": "Número de tramos"}


def mapa_png(red: RedVial, aristas, conductividad, nodos_demanda) -> bytes:
    # Dibuja el mapa del escenario y lo devuelve como bytes de una imagen PNG
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=160)
    # 1) Todas las calles de la ciudad en gris claro, como fondo
    for e in range(red.m):
        ax.plot([red.lon[red.u[e]], red.lon[red.v[e]]], [red.lat[red.u[e]], red.lat[red.v[e]]], color="#c8c8c8", lw=0.4)
    # 2) La red propuesta en rojo; el grosor depende de la conductividad (normalizada con el máximo)
    dmax = max((conductividad[e] for e in aristas), default=1) or 1
    for e in aristas:
        ax.plot([red.lon[red.u[e]], red.lon[red.v[e]]], [red.lat[red.u[e]], red.lat[red.v[e]]],
                color="#c0392b", lw=0.8 + 3.2 * conductividad[e] / dmax, solid_capstyle="round")
    # 3) Los puntos de demanda en azul oscuro, encima de todo (zorder alto)
    ax.scatter(red.lon[nodos_demanda], red.lat[nodos_demanda], s=18, color="#1f3864", zorder=5)
    ax.set_aspect(1 / 0.948)  # corrige la deformación lat/lon (0.948 ≈ cos de la latitud de Cd. del Carmen)
    ax.axis("off")
    # Atribución obligatoria de OpenStreetMap
    ax.text(0.99, 0.01, "Datos viales: © colaboradores de OpenStreetMap (ODbL)", transform=ax.transAxes, ha="right", fontsize=6, color="#666")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)  # libera la memoria de la figura
    return buf.getvalue()


def generar(red: RedVial, esc, ind, ref) -> bytes:
    # esc = escenario (db.Escenario), ind = indicadores (db.IndicadorEscenario), ref = referencias de comparación
    est = getSampleStyleSheet()  # estilos de texto predefinidos (Title, Normal, Heading2...)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title=f"RutaCarmen - {esc.nombre}")
    modo = {"camiones": "Red de camión urbano", "personalizado": "Personalizado"}.get(esc.modo, esc.modo)
    # h = lista de elementos del documento, en orden de aparición
    h = [Paragraph(f"RutaCarmen · Reporte del escenario «{esc.nombre}»", est["Title"]),
         Paragraph(f"Modo: {modo} · Iteraciones: {esc.iteraciones} · Convergió: {'sí' if esc.convergio else 'no'} · "
                   f"Puntos de demanda: {len(esc.nodos_demanda)}", est["Normal"]), Spacer(1, 8),
         Image(io.BytesIO(mapa_png(red, esc.aristas, esc.conductividad, esc.nodos_demanda)), width=17 * cm, height=10.4 * cm),
         Paragraph("El grosor de cada tramo es proporcional a su conductividad final (flujo que transporta).", est["Italic"]),
         Spacer(1, 10), Paragraph("Indicadores", est["Heading2"])]
    # Tabla comparativa: escenario vs. árbol mínimo vs. red completa
    a, c = ref["arbol_minimo"], ref["red_completa"]
    filas = [["Indicador", "Escenario", "Árbol mínimo", "Red completa"]]
    for k in ("longitud_km", "distancia_media_km", "tolerancia_fallas", "cobertura_pct", "num_aristas"):
        filas.append([NOMBRES[k], getattr(ind, k), a.get(k), c.get(k)])
    filas.append([NOMBRES["costo_relativo"], ind.costo_relativo, "1.00", "—"])
    filas.append([NOMBRES["eficiencia_relativa"], ind.eficiencia_relativa, "—", "1.00"])
    t = Table(filas, colWidths=[7 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm])
    # Estilo: encabezado azul claro, cuadrícula gris, letra 9 y números centrados
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (1, 1), (-1, -1), "CENTER")]))
    h += [t, Spacer(1, 10), Paragraph("Parámetros del modelo", est["Heading2"])]
    # Parámetros en una sola línea: "mu = 1.5 · I0 = 3.0 · ..."
    p = esc.parametros
    h.append(Paragraph(" · ".join(f"{k} = {p[k]}" for k in ("mu", "I0", "dt", "umbral", "iteraciones", "estrategia", "semilla") if k in p), est["Normal"]))
    h.append(Spacer(1, 8))
    # Referencia y aviso de alcance al pie
    h.append(Paragraph("Modelo: Tero et al. (2010), Rules for biologically inspired adaptive network design, Science 327:439-442. "
                       "La red propuesta es un apoyo a la planeación y no sustituye estudios de ingeniería, ambientales ni financieros.", est["Italic"]))
    doc.build(h)  # arma el PDF dentro de buf
    return buf.getvalue()
