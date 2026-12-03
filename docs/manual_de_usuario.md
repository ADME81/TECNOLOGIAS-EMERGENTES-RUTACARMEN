# Manual de usuario de RutaCarmen

RutaCarmen muestra propuestas de red de transporte masivo para Ciudad del Carmen y permite compararlas, probarlas ante inundaciones y opinar sobre ellas. Este manual está organizado por perfil.

## Ciudadano (o visitante)

**Ver una propuesta.** En *Explorar*, elige un escenario. La red aparece en amarillo; los tramos más gruesos son los que conectan más colonias.

**Ver cómo se formó la red.** Usa la barra inferior del mapa:

- **▶** reproduce la animación del moho, desde la malla completa hasta la red final.
- La barra deslizante lleva a cualquier iteración.
- El selector cambia la velocidad.

**Saber si la red pasa cerca de tu casa.** En *Explorar*, haz clic sobre tu domicilio en el mapa. El aviso indica a cuántos metros está el tramo más cercano y si queda dentro de 500 m.

**Opinar.** Crea una cuenta desde *Iniciar sesión → Crear una cuenta*. Elige un escenario publicado, califícalo de 1 a 5 y escribe tu comentario.

**Probar una inundación.** En *Fallas*:

1. Elige el escenario.
2. Ajusta el radio de la zona.
3. Haz clic en el mapa donde se inunda.
4. Pulsa *Simular la falla*.

Los tramos rojos se cierran y los punteados son críticos: si uno de ellos falla, la red se divide.

## Planeador municipal

**Crear un escenario.** En *Simular*, escribe un nombre y elige el tipo de red:

- **Red de camión urbano:** la propuesta; más cobertura y caminos de respaldo ante inundaciones.
- **Personalizado:** ajustas μ (competencia entre tubos), I₀ (flujo), iteraciones, paso de tiempo, umbral de poda y semilla.

Pulsa *Ejecutar simulación*. Al terminar, el escenario se abre en *Explorar* como borrador.

**Publicar.** En *Explorar*, pulsa *Publicar para la ciudadanía*. Solo los escenarios publicados son visibles para los ciudadanos.

**Comparar.** En *Comparar*, marca los escenarios. La tabla añade dos referencias y, si se capturaron, las rutas actuales:

- **Árbol mínimo:** la red más corta que une todos los puntos.
- **Red vial completa:** la menor distancia posible.

**Reporte.** En *Explorar*, pulsa *Descargar reporte PDF*.

## Pestaña IA

**Recomendador de paradas (planeador o administrador).** Elige un escenario terminado, el número de paradas a sugerir y pulsa **Recomendar con IA**. En el mapa aparecen círculos morados numerados con su radio de 500 m, y en el panel la lista ordenada por cuántas personas cubriría cada sugerencia, según el Censo 2020 del INEGI. Para probar una sugerencia, el administrador la agrega como punto de demanda y el planeador vuelve a simular.

**Asistente (todos).** Pulsa una de las preguntas frecuentes o escribe la tuya. Cada respuesta dice si la generó el modelo de lenguaje (solo cuando el servidor tiene configurada una clave de API) o el explicador local. El asistente solo usa los indicadores del escenario.

## Administrador

**Presentación del proyecto.** Al iniciar sesión como administrador, la vista *Explorar* muestra arriba el recuadro *Presentación del proyecto*. Pulsa *Abrir* y se abre en otra pestaña la página con el plan, los archivos, el sistema funcionando y la consola. Los demás perfiles no ven el recuadro.

**Puntos de demanda.** En *Administrar*:

- **Agregar:** haz clic en el mapa para ubicar el punto nuevo.
- **Editar:** elige un punto de la lista.
- **Peso:** captura la población de la colonia (INEGI, Censo 2020 por AGEB) y anota la fuente.
- **Activar o desactivar:** los puntos inactivos no se usan en las simulaciones nuevas.

**Rutas actuales.** Prepara un CSV con las columnas `ruta, orden, lat, lon` (ver `datos/ejemplo_formato_rutas.csv`) y pulsa *Importar rutas*. Cada ruta se ajusta a las calles del grafo y aparece en el mapa como línea azul punteada.

**Usuarios.** Cambia el perfil de cualquier cuenta con el selector de la lista. No puedes quitarte a ti mismo el perfil de administrador.

## Mensajes frecuentes

| Mensaje | Qué hacer |
| --- | --- |
| Ninguna arista de la red propuesta queda dentro de la zona indicada | Haz clic más cerca de un tramo amarillo o aumenta el radio |
| Tu perfil no tiene permiso para esta acción | Pide al administrador el perfil de planeador |
| mu debe estar entre 0.5 y 4 | Corrige el parámetro en el modo personalizado |
| La red se reconectó tras la poda | El umbral de poda fue muy alto; bájalo o sube I₀ |
