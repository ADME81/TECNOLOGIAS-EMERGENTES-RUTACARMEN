# Aportación Individual — Alan Daniel Matuz Enríquez

- **Rol:** Líder de Implantación y Gestión (Product Owner)
- **Dedicación registrada:** `87.2 horas-persona` (`20 %` del proyecto)
- **Detalle original:** [LEEME_Alan_Matuz.txt](LEEME_Alan_Matuz.txt)

## Resumen de responsabilidades y entregables

1. **Planeación, gestión y documentación general**
   - Plan del proyecto ampliado (alcance, cronograma, PERT, riesgos, horas-persona y matriz RACI): [`Plan_Proyecto_RutaCarmen_Completo_Ampliado (1).pdf`](rutacarmen/docs/Plan_Proyecto_RutaCarmen_Completo_Ampliado%20(1).pdf)
   - Administración del repositorio, configuración base de Git y portada del proyecto: [`README.md`](rutacarmen/README.md), [`.gitignore`](rutacarmen/.gitignore)
   - Documentación técnica integral del sistema: [`DOCUMENTACION_TECNICA.md`](rutacarmen/docs/DOCUMENTACION_TECNICA.md)
   - Gestión y eventos Scrum, estado del arte e innovación, y guion de pitch de venta (`E08`). *(Nota: `E01` Ficha técnica y `E16` Acta de cierre figuran en el registro de tareas como pendientes de anexar al repositorio).*

2. **Prueba de concepto (PoC, `E05`)**
   - Cuaderno computacional interactivo compatible con Jupyter y Google Colab: [`prueba_de_concepto_physarum.ipynb`](rutacarmen/notebooks/prueba_de_concepto_physarum.ipynb)
   - Script generador del cuaderno: [`crear_notebook.py`](rutacarmen/scripts/crear_notebook.py)
   - Informe técnico de la Prueba de Concepto: [`Documento Técnico - Prueba de Concepto RutaCarmen.pdf`](rutacarmen/docs/Documento%20T%C3%A9cnico%20-%20Prueba%20de%20Concepto%20RutaCarmen.pdf)

3. **Insumos geográficos base y escenarios semilla**
   - Descarga de 15 teselas XML de OpenStreetMap para Ciudad del Carmen: [`descargar_osm.py`](rutacarmen/scripts/descargar_osm.py) y `rutacarmen/datos/osm_teselas/t00.osm` a `t14.osm`
   - Selección y geocodificación de los 24 puntos de demanda iniciales con Nominatim: [`puntos_demanda.csv`](rutacarmen/datos/puntos_demanda.csv) y [`geocodificacion_nominatim.json`](rutacarmen/datos/geocodificacion_nominatim.json)
   - Plantilla tabular para importación de rutas municipales: [`ejemplo_formato_rutas.csv`](rutacarmen/datos/ejemplo_formato_rutas.csv)
   - Pre-cálculo de escenarios iniciales para demostración (red base y falla en Calle 21): [`precalcular_escenarios.py`](rutacarmen/scripts/precalcular_escenarios.py) y [`escenarios_semilla.json`](rutacarmen/datos/escenarios_semilla.json)

## Inventario de archivos (`28` archivos + `LEEME`)

- `LEEME_Alan_Matuz.txt`
- `rutacarmen/.gitignore`
- `rutacarmen/README.md`
- `rutacarmen/datos/ejemplo_formato_rutas.csv`
- `rutacarmen/datos/escenarios_semilla.json`
- `rutacarmen/datos/geocodificacion_nominatim.json`
- `rutacarmen/datos/osm_teselas/t00.osm` … `t14.osm` (15 teselas)
- `rutacarmen/datos/puntos_demanda.csv`
- `rutacarmen/docs/DOCUMENTACION_TECNICA.md`
- `rutacarmen/docs/Documento Técnico - Prueba de Concepto RutaCarmen.pdf`
- `rutacarmen/docs/Plan_Proyecto_RutaCarmen_Completo_Ampliado (1).pdf`
- `rutacarmen/notebooks/prueba_de_concepto_physarum.ipynb`
- `rutacarmen/scripts/crear_notebook.py`
- `rutacarmen/scripts/descargar_osm.py`
- `rutacarmen/scripts/precalcular_escenarios.py`
