# Partes Individuales por Integrante — RutaCarmen (v1.6)

Esta carpeta organiza el proyecto **RutaCarmen** en entregas individuales por integrante del equipo de **Tecnología Emergente** (*Ingeniería de Software · Universidad Autónoma del Carmen*), conservando exactamente los archivos y registros de aportación (`LEEME_*.txt`) correspondientes a cada miembro.

> **Total del proyecto:** `436.0` horas-persona distribuidas equitativamente en `87.2` horas-persona (`20 %`) por integrante.

## Índice de carpetas individuales

| Integrante | Rol | Horas-persona | Archivos incluidos | Documentación individual |
| --- | --- | :---: | :---: | --- |
| **Alan Daniel Matuz Enríquez** | Líder de implantación y gestión (Product Owner) | `87.2 h` (`20 %`) | 28 (+ `LEEME`) | [Alan_Matuz/README.md](Alan_Matuz/README.md) · [LEEME_Alan_Matuz.txt](Alan_Matuz/LEEME_Alan_Matuz.txt) |
| **Gael Alberto Vázquez Velázquez** | Ingeniero tecnológico de despliegue | `87.2 h` (`20 %`) | 15 (+ `LEEME`) | [Gael_Vazquez/README.md](Gael_Vazquez/README.md) · [LEEME_Gael_Vazquez.txt](Gael_Vazquez/LEEME_Gael_Vazquez.txt) |
| **Carlos Rafael Méndez González** | Especialista funcional y configuración | `87.2 h` (`20 %`) | 15 (+ `LEEME`) | [Carlos_Mendez/README.md](Carlos_Mendez/README.md) · [LEEME_Carlos_Mendez.txt](Carlos_Mendez/LEEME_Carlos_Mendez.txt) |
| **Alison Verónica Cabral Rodríguez** | Analista de operación y conversión | `87.2 h` (`20 %`) | 16 (+ `LEEME`) | [Alison_Cabral/README.md](Alison_Cabral/README.md) · [LEEME_Alison_Cabral.txt](Alison_Cabral/LEEME_Alison_Cabral.txt) |
| **Gabriel Ernesto González Palomo** | Diseñador de capacitación (Scrum Master y calidad) | `87.2 h` (`20 %`) | 17 (+ `LEEME`) | [Gabriel_Gonzalez/README.md](Gabriel_Gonzalez/README.md) · [LEEME_Gabriel_Gonzalez.txt](Gabriel_Gonzalez/LEEME_Gabriel_Gonzalez.txt) |

## Cómo se integran estas partes

1. **Gestión, datos geográficos base y PoC (`Alan_Matuz`):** define el plan del proyecto, descarga las 15 teselas viales de OpenStreetMap, geocodifica los 24 puntos de demanda con Nominatim, desarrolla la prueba de concepto (`notebooks/prueba_de_concepto_physarum.ipynb`) y genera los escenarios semilla.
2. **Motor matemático, INEGI y cobertura (`Alison_Cabral`):** construye el grafo vial (`grafo_carmen.json`), normaliza el Censo INEGI 2020 (ITER y AGEB), implementa el motor *Physarum* (`physarum.py`), los indicadores, la simulación de fallas, el recomendador k-means y el script de migración entre bases de datos.
3. **API REST, persistencia, seguridad y despliegue (`Gael_Vazquez`):** diseña la arquitectura/E-R, implementa FastAPI (`main.py`, `servicios.py`), SQLAlchemy (`db.py`), autenticación JWT/PBKDF2 (`seguridad.py`), Supabase RLS (`supabase/migracion.sql`), Docker y los lanzadores locales.
4. **Interfaz web y asistente de IA (`Carlos_Mendez`):** desarrolla la SPA en React + Vite (`App.jsx`), el mapa interactivo en Leaflet con animación (`Mapa.jsx`), el cliente HTTP (`api.js`), las vistas por perfil y el asistente explicativo con NVIDIA/Gemini/Claude y respaldo local (`asistente.py`).
5. **Calidad, pruebas, reportes PDF y manuales (`Gabriel_Gonzalez`):** crea la suite de 38 funciones de prueba (`backend/tests/`), el flujo CI de GitHub Actions, la validación del recomendador, el generador de reportes PDF (`reporte.py`), la referencia de la API y los manuales con capturas.
