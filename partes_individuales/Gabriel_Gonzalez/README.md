# Aportación Individual — Gabriel Ernesto González Palomo

- **Rol:** Diseñador de Capacitación (Scrum Master y Calidad)
- **Dedicación registrada:** `87.2 horas-persona` (`20 %` del proyecto)
- **Detalle original:** [LEEME_Gabriel_Gonzalez.txt](LEEME_Gabriel_Gonzalez.txt)

## Resumen de responsabilidades y entregables

1. **Pruebas automatizadas e integración continua**
   - Suite de pruebas unitarias del motor *Physarum*, indicadores y fallas: [`test_motor.py`](rutacarmen/backend/tests/test_motor.py)
   - Pruebas del recomendador k-means y proveedores de asistente IA: [`test_ia.py`](rutacarmen/backend/tests/test_ia.py)
   - Pruebas de integración de la API REST, autenticación y permisos: [`test_api.py`](rutacarmen/backend/tests/test_api.py)
   - Configuración de `pytest` y dependencias de desarrollo: [`pytest.ini`](rutacarmen/backend/pytest.ini), [`requirements-dev.txt`](rutacarmen/backend/requirements-dev.txt)
   - Flujo de GitHub Actions (`pytest --cov=app --cov-fail-under=70` y compilación Vite): [`pruebas.yml`](rutacarmen/.github/workflows/pruebas.yml)

2. **Validación del recomendador y reporte PDF**
   - Comparación cuantitativa entre paradas sugeridas por IA y puntos manuales: [`validar_recomendador.py`](rutacarmen/scripts/validar_recomendador.py) y [`validacion_ia.json`](rutacarmen/datos/validacion_ia.json)
   - Generador en memoria de mapas PNG (`matplotlib`) y reportes PDF tamaño carta (`ReportLab`): [`reporte.py`](rutacarmen/backend/app/reporte.py)

3. **Kit de capacitación, manuales y referencia de API (`E15`)**
   - Referencia técnica de los endpoints REST y matriz de permisos: [`API_REFERENCIA.md`](rutacarmen/docs/API_REFERENCIA.md)
   - Manual de usuario por perfil y versión PDF operativa: [`manual_de_usuario.md`](rutacarmen/docs/manual_de_usuario.md), [`Manual de Usuario - RutaCarmen v1.6.pdf`](rutacarmen/docs/Manual%20de%20Usuario%20-%20RutaCarmen%20v1.6.pdf)
   - Manual técnico formal v1.6: [`Manual_Tecnico_RutaCarmen_v1.6.docx`](rutacarmen/docs/Manual_Tecnico_RutaCarmen_v1.6.docx)
   - Capturas de pantalla del sistema para documentación: `rutacarmen/docs/img/` (`explorar.png`, `comparar.png`, `falla.png`, `movil.png`)
   - *(Nota: `E07` Reporte de calidad en PDF y el enlace del videotutorial figuran en el registro de tareas como pendientes de anexar al repositorio).*

## Inventario de archivos (`17` archivos + `LEEME`)

- `LEEME_Gabriel_Gonzalez.txt`
- `rutacarmen/.github/workflows/pruebas.yml`
- `rutacarmen/backend/app/reporte.py`
- `rutacarmen/backend/pytest.ini`
- `rutacarmen/backend/requirements-dev.txt`
- `rutacarmen/backend/tests/test_api.py`
- `rutacarmen/backend/tests/test_ia.py`
- `rutacarmen/backend/tests/test_motor.py`
- `rutacarmen/datos/validacion_ia.json`
- `rutacarmen/docs/API_REFERENCIA.md`
- `rutacarmen/docs/Manual de Usuario - RutaCarmen v1.6.pdf`
- `rutacarmen/docs/Manual_Tecnico_RutaCarmen_v1.6.docx`
- `rutacarmen/docs/img/comparar.png`
- `rutacarmen/docs/img/explorar.png`
- `rutacarmen/docs/img/falla.png`
- `rutacarmen/docs/img/movil.png`
- `rutacarmen/docs/manual_de_usuario.md`
- `rutacarmen/scripts/validar_recomendador.py`
