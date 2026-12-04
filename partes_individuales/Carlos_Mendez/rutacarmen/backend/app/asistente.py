"""IA · Asistente que explica un escenario en palabras simples.

Si hay una clave de API, la pregunta y los indicadores del escenario se envían a un modelo de lenguaje con
instrucciones de responder solo con esos datos:
- NVIDIA_API_KEY: modelos abiertos de NVIDIA (build.nvidia.com, gratis para pruebas). Es la opción por defecto.
- GEMINI_API_KEY: Google Gemini (plan gratuito de Google AI Studio).
- ANTHROPIC_API_KEY: Claude, de Anthropic (de pago). Si no hay clave, no hay internet o
el servicio falla, responde un explicador local basado en reglas, para que el sistema funcione siempre.

Al modelo solo se le mandan indicadores agregados del escenario; nunca datos de usuarios.
"""
from __future__ import annotations

import json
import os
import unicodedata  # para quitar acentos de la pregunta
import urllib.error
import urllib.request  # peticiones HTTP sin librerías externas

# Direcciones de las tres APIs de modelos de lenguaje
API_URL = "https://api.anthropic.com/v1/messages"
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"

# Instrucciones de sistema: limitan al modelo a los datos del escenario y definen cada indicador
INSTRUCCIONES = (
    "Eres el asistente de RutaCarmen, un sistema que diseña la red de camión urbano de Ciudad del Carmen con el modelo "
    "del moho Physarum polycephalum (Tero et al., 2010). Responde en español, en un máximo de 120 palabras, con "
    "palabras sencillas para un ciudadano o un funcionario municipal. Usa SOLO los datos del escenario que se te dan; "
    "si la respuesta no está en ellos, dilo. No inventes cifras, costos ni nombres. Definiciones: longitud = km de "
    "calles que usa la red; distancia media = recorrido promedio entre puntos de demanda por la red; tolerancia a "
    "fallas = parte de los tramos que tienen camino alterno (0 a 1); cobertura = porcentaje de esquinas de la ciudad "
    "a 500 m o menos de la red; ciudad_inegi = cifras del Censo 2020 (INEGI) de toda Ciudad del Carmen, como el "
    "porcentaje de viviendas sin automóvil."
)


def contexto(esc: dict, recomendacion: dict | None = None, ciudad: dict | None = None) -> dict:
    # Arma el resumen del escenario que se le manda al modelo (solo cifras agregadas, sin usuarios)
    ind = esc.get("indicadores") or {}
    c = {"nombre": esc.get("nombre"), "iteraciones": esc.get("iteraciones"), "convergio": esc.get("convergio"),
         "parametros": {k: esc.get("parametros", {}).get(k) for k in ("mu", "I0")},
         "indicadores": {k: ind.get(k) for k in ("longitud_km", "distancia_media_km", "tolerancia_fallas", "cobertura_pct",
                                                 "costo_relativo", "eficiencia_relativa")},
         "puntos_de_demanda": len(esc.get("nodos_demanda") or []), "red_vial_km": 192.8}  # 192.8 km = red vial completa
    # Datos opcionales: resultado de una falla y recomendaciones del k-means
    if esc.get("falla"):
        c["falla"] = esc["falla"]
    if ciudad:
        # Cifras de la ciudad del ITER 2020 (INEGI): población y viviendas sin automóvil, para hablar de demanda de transporte
        c["ciudad_inegi"] = {k: ciudad.get(k) for k in ("poblacion", "viviendas_habitadas", "pct_viviendas_sin_auto",
                                                        "pct_viviendas_con_moto", "pct_viviendas_con_bici", "adultos_mayores")}
    if recomendacion:
        c["recomendacion_ia"] = {"poblacion_sin_cobertura": recomendacion.get("poblacion_sin_cobertura"),
                                 "cobertura_poblacion_pct": recomendacion.get("cobertura_poblacion_pct"),
                                 "sugerencias": [{k: s[k] for k in ("calle", "poblacion_que_cubriria")} for s in recomendacion.get("sugerencias", [])[:5]]}
    return c


def _sin_acentos(t: str) -> str:
    # "Inundación" -> "inundacion": descompone las letras acentuadas (NFD) y quita las marcas (categoría Mn)
    return "".join(ch for ch in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(ch) != "Mn")


def explicar_local(pregunta: str, c: dict) -> str:
    """Explicador por reglas: elige qué indicador explicar según las palabras de la pregunta."""
    i = c["indicadores"]
    p = _sin_acentos(pregunta)
    km, dm, tf, cob = i.get("longitud_km"), i.get("distancia_media_km"), i.get("tolerancia_fallas"), i.get("cobertura_pct")
    partes = []  # cada regla que coincide agrega una oración
    # Se buscan raíces de palabras ("camin" cubre camino, caminar, caminando...)
    if any(w in p for w in ("cobertura", "cerca", "camin", "500", "colonia", "llega")) and cob is not None:
        partes.append(f"La red deja a 500 m o menos el {cob:.1f} % de las esquinas de la ciudad, una distancia que se camina en unos 6 minutos.")
    if any(w in p for w in ("inund", "lluvia", "falla", "corte", "cierra", "nortes")) and tf is not None:
        partes.append(f"Su tolerancia a fallas es {tf:.2f}: el {tf * 100:.0f} % de los tramos tiene un camino alterno, así que si se cierra una calle los camiones pueden desviarse.")
    if any(w in p for w in ("costo", "cuesta", "km", "largo", "longitud", "invers", "dinero")) and km is not None:
        partes.append(f"Usa {km:.1f} km de calles, el {km / c['red_vial_km'] * 100:.0f} % de los {c['red_vial_km']} km de la red vial; la inversión en paradas y mantenimiento se concentra ahí.")
    if any(w in p for w in ("distancia", "tiempo", "viaje", "recorrido", "rapido")) and dm is not None:
        partes.append(f"En promedio, el recorrido por la red entre dos puntos de demanda es de {dm:.2f} km.")
    if any(w in p for w in ("iterac", "converg", "moho", "como funciona", "physarum", "modelo")):
        partes.append(f"El modelo del moho repitió el cálculo {c['iteraciones']} veces hasta que la red dejó de cambiar: los tubos con más flujo se engrosaron y los que no se usaban desaparecieron.")
    if any(w in p for w in ("recomiend", "parada", "agregar", "mejorar", "ia", "donde")) and c.get("recomendacion_ia"):
        r = c["recomendacion_ia"]
        s = r["sugerencias"][:1]  # solo la mejor sugerencia
        if s:
            partes.append(f"El recomendador encontró {r['poblacion_sin_cobertura']:,} habitantes a más de 500 m de la red; el mejor lugar para un punto nuevo está cerca de {s[0]['calle'] or 'la zona marcada'} y cubriría a unas {s[0]['poblacion_que_cubriria']:,} personas.")
    if any(w in p for w in ("auto", "carro", "coche", "vivienda", "habitantes", "demanda", "quien usa", "quienes")) and c.get("ciudad_inegi"):
        ci = c["ciudad_inegi"]
        partes.append(f"Según el Censo 2020 del INEGI, Ciudad del Carmen tiene {ci['poblacion']:,} habitantes y el {ci['pct_viviendas_sin_auto']:.1f} % "
                      f"de sus {ci['viviendas_habitadas']:,} viviendas habitadas no tiene automóvil: esas familias dependen del transporte público.")
    # Si ninguna regla coincidió, da un resumen general del escenario
    if not partes:
        partes.append(f"Esta red de camión urbano mide {km:.1f} km, deja a 500 m o menos el {cob:.1f} % de las esquinas, "
                      f"tiene tolerancia a fallas de {tf:.2f} y un recorrido promedio de {dm:.2f} km entre puntos."
                      if None not in (km, cob, tf, dm) else "Este escenario todavía no tiene indicadores.")
    return " ".join(partes)


def preguntar_llm(pregunta: str, c: dict, clave: str, modelo: str, timeout: float = 25.0) -> str:
    # Llamada a la API de Claude (Anthropic): formato "messages" con instrucciones en "system"
    cuerpo = {"model": modelo, "max_tokens": 400, "system": INSTRUCCIONES,
              "messages": [{"role": "user", "content": f"Datos del escenario (JSON):\n{json.dumps(c, ensure_ascii=False)}\n\nPregunta: {pregunta}"}]}
    req = urllib.request.Request(API_URL, data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"x-api-key": clave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    # La respuesta viene en bloques; se juntan solo los de tipo texto
    return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text").strip()


def preguntar_nvidia(pregunta: str, c: dict, clave: str, modelo: str, timeout: float = 25.0) -> str:
    """API compatible con OpenAI de NVIDIA. Se apaga el modo de razonamiento para que responda rápido."""
    cuerpo = {"model": modelo, "max_tokens": 400, "temperature": 0.3,  # temperatura baja = respuestas más precisas
              "chat_template_kwargs": {"enable_thinking": False},
              "messages": [{"role": "system", "content": INSTRUCCIONES},
                           {"role": "user", "content": f"Datos del escenario (JSON):\n{json.dumps(c, ensure_ascii=False)}\n\nPregunta: {pregunta}"}]}
    req = urllib.request.Request(NVIDIA_URL, data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {clave}", "content-type": "application/json",
                                          "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    return (d["choices"][0]["message"].get("content") or "").strip()


def preguntar_gemini(pregunta: str, c: dict, clave: str, modelo: str, timeout: float = 25.0) -> str:
    # Llamada a la API de Google Gemini (formato "contents" / "parts")
    cuerpo = {"system_instruction": {"parts": [{"text": INSTRUCCIONES}]},
              "contents": [{"role": "user", "parts": [{"text": f"Datos del escenario (JSON):\n{json.dumps(c, ensure_ascii=False)}\n\nPregunta: {pregunta}"}]}],
              "generationConfig": {"maxOutputTokens": 1024, "temperature": 0.3}}
    req = urllib.request.Request(GEMINI_URL.format(modelo=modelo), data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"x-goog-api-key": clave, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    partes = d.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    # Se omiten las partes de "pensamiento" interno del modelo
    return "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()


def proveedor() -> tuple[str, str, str] | None:
    """(nombre, clave, modelo) del modelo de lenguaje configurado, o None si no hay clave."""
    # Orden de prioridad: NVIDIA, luego Gemini, luego Claude
    if os.getenv("NVIDIA_API_KEY", "").strip():
        return "nvidia", os.getenv("NVIDIA_API_KEY").strip(), os.getenv("ASISTENTE_MODELO", "nvidia/nemotron-3.5-lightning-30b-a3b")
    if os.getenv("GEMINI_API_KEY", "").strip():
        return "gemini", os.getenv("GEMINI_API_KEY").strip(), os.getenv("ASISTENTE_MODELO", "gemini-flash-latest")
    if os.getenv("ANTHROPIC_API_KEY", "").strip():
        return "claude", os.getenv("ANTHROPIC_API_KEY").strip(), os.getenv("ASISTENTE_MODELO", "claude-haiku-5-5")
    return None


def responder(pregunta: str, c: dict) -> dict:
    # Punto de entrada que usa main.py: intenta el modelo de lenguaje y, si falla, usa el explicador local
    prov = proveedor()
    if prov:
        nombre, clave, modelo = prov
        try:
            # Elige la función según el proveedor (Claude es la opción por defecto del diccionario)
            funcion = {"nvidia": preguntar_nvidia, "gemini": preguntar_gemini}.get(nombre, preguntar_llm)
            texto = funcion(pregunta, c, clave, modelo)
            if texto:
                return {"respuesta": texto, "fuente": "modelo de lenguaje", "modelo": modelo}
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError) as e:
            # Sin internet, clave inválida o respuesta inesperada: no se rompe, responde el explicador local
            return {"respuesta": explicar_local(pregunta, c), "fuente": "explicador local",
                    "nota": f"No se pudo consultar el modelo de lenguaje ({type(e).__name__}); se usó la explicación local."}
    return {"respuesta": explicar_local(pregunta, c), "fuente": "explicador local"}
