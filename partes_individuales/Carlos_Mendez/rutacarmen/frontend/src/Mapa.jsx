// SS5 · Mapa interactivo (Leaflet). Las capas se manejan de forma imperativa para poder
// redibujar más de 1,600 tramos en cada cuadro de la animación sin recrear objetos.
import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const COLOR = { red: '#f2b705', borde: '#8a5a00', base: '#9fb1b8', ruta: '#1f7a8c', cerrada: '#c2412d', punto: '#1d3640' }

export default function Mapa({ red, puntos, conductividad, aristasRed, rutas, cerradas, criticas, marca, radio, modoClic, alClic, enfocar, sugerencias }) {
  const caja = useRef(null)
  const mapa = useRef(null)
  const capas = useRef({})

  // creación del mapa
  useEffect(() => {
    const m = L.map(caja.current, { zoomControl: false, preferCanvas: true, attributionControl: true })
    L.control.zoom({ position: 'topright' }).addTo(m)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19, className: 'teselas',
      attribution: '© <a href="https://www.openstreetmap.org/copyright">colaboradores de OpenStreetMap</a>',
    }).addTo(m)
    m.setView([18.648, -91.81], 14)
    const renderer = L.canvas({ padding: 0.3 })
    capas.current = {
      renderer,
      base: L.layerGroup().addTo(m),
      rutas: L.layerGroup().addTo(m),
      red: L.layerGroup().addTo(m),
      fallas: L.layerGroup().addTo(m),
      puntos: L.layerGroup().addTo(m),
      marca: L.layerGroup().addTo(m),
      ia: L.layerGroup().addTo(m),
      tramos: [],
    }
    mapa.current = m
    const obs = new ResizeObserver(() => m.invalidateSize())
    obs.observe(caja.current)
    return () => { obs.disconnect(); m.remove() }
  }, [])

  // red vial base + polilíneas reutilizables para la red propuesta
  useEffect(() => {
    const c = capas.current
    if (!red || !mapa.current) return
    c.base.clearLayers(); c.red.clearLayers()
    const n = red.nodos
    c.tramos = red.aristas.map(([u, v]) => {
      L.polyline([n[u], n[v]], { renderer: c.renderer, color: COLOR.base, weight: 0.8, opacity: 0.7, interactive: false }).addTo(c.base)
      return L.polyline([n[u], n[v]], { renderer: c.renderer, color: COLOR.red, weight: 0, opacity: 0, interactive: false, lineCap: 'round' }).addTo(c.red)
    })
  }, [red])

  // encuadre inicial: la zona urbana donde están los puntos de demanda
  const encuadrado = useRef(false)
  useEffect(() => {
    if (encuadrado.current || !puntos?.length || !mapa.current) return
    encuadrado.current = true
    const lats = puntos.map(p => p.lat), lons = puntos.map(p => p.lon)
    mapa.current.fitBounds([[Math.min(...lats), Math.min(...lons)], [Math.max(...lats), Math.max(...lons)]], { padding: [40, 40] })
  }, [puntos])

  // conductividad (cuadro de la animación o resultado final)
  useEffect(() => {
    const t = capas.current.tramos
    if (!t.length) return
    if (!conductividad) { t.forEach(p => p.setStyle({ weight: 0, opacity: 0 })); return }
    const visibles = aristasRed ? new Set(aristasRed) : null
    let max = 0
    conductividad.forEach((d, i) => { if ((!visibles || visibles.has(i)) && d > max) max = d })
    max = max || 1
    conductividad.forEach((d, i) => {
      const r = d / max
      if ((visibles && !visibles.has(i)) || r < 0.02) t[i].setStyle({ weight: 0, opacity: 0 })
      else t[i].setStyle({ weight: 1.2 + 6.5 * Math.sqrt(r), opacity: 0.35 + 0.65 * r, color: r > 0.5 ? COLOR.red : '#e3a400' })
    })
  }, [conductividad, aristasRed, red])

  // rutas actuales
  useEffect(() => {
    const c = capas.current
    c.rutas.clearLayers()
    ;(rutas || []).forEach(rt => L.polyline(rt.puntos, { color: COLOR.ruta, weight: 3, dashArray: '6 6', opacity: 0.9 })
      .bindTooltip(rt.nombre, { sticky: true }).addTo(c.rutas))
  }, [rutas])

  // tramos cerrados por falla y tramos críticos
  useEffect(() => {
    const c = capas.current
    c.fallas.clearLayers()
    if (!red) return
    const n = red.nodos
    ;(criticas || []).forEach(e => { const [u, v] = red.aristas[e]; L.polyline([n[u], n[v]], { renderer: c.renderer, color: COLOR.cerrada, weight: 3, opacity: 0.55, dashArray: '2 5' }).addTo(c.fallas) })
    ;(cerradas || []).forEach(e => { const [u, v] = red.aristas[e]; L.polyline([n[u], n[v]], { renderer: c.renderer, color: COLOR.cerrada, weight: 7, opacity: 0.95 }).addTo(c.fallas) })
  }, [cerradas, criticas, red])

  // puntos de demanda
  useEffect(() => {
    const c = capas.current
    c.puntos.clearLayers()
    ;(puntos || []).forEach(p => L.circleMarker([p.lat, p.lon], {
      radius: p.tipo === 'acceso' ? 6 : 5, color: '#fff', weight: 2, fillColor: p.activo === false ? '#9aa' : COLOR.punto, fillOpacity: 1,
    }).bindTooltip(`<strong>${p.nombre}</strong>${p.peso !== 1 ? `<br>peso ${p.peso}` : ''}`, { direction: 'top', offset: [0, -4] }).addTo(c.puntos))
  }, [puntos])

  // paradas sugeridas por el recomendador de IA
  useEffect(() => {
    const c = capas.current
    c.ia.clearLayers()
    ;(sugerencias || []).forEach(s => {
      L.circle([s.lat, s.lon], { radius: 500, color: '#7b3fa0', weight: 1.5, dashArray: '4 6', fillColor: '#7b3fa0', fillOpacity: 0.08, interactive: false }).addTo(c.ia)
      L.marker([s.lat, s.lon], { icon: L.divIcon({ className: 'pin-ia', html: `<span>${s.orden}</span>`, iconSize: [26, 26] }) })
        .bindTooltip(`<strong>Sugerencia ${s.orden}</strong><br>${s.calle || 'Esquina ' + s.nodo}<br>cubriría a ${s.poblacion_que_cubriria.toLocaleString('es-MX')} personas`, { direction: 'top' }).addTo(c.ia)
    })
  }, [sugerencias])

  // marca de clic (domicilio, zona inundada o punto nuevo)
  useEffect(() => {
    const c = capas.current
    c.marca.clearLayers()
    if (!marca) return
    if (radio) L.circle(marca, { radius: radio, color: COLOR.cerrada, weight: 1.5, fillColor: COLOR.cerrada, fillOpacity: 0.12 }).addTo(c.marca)
    L.circleMarker(marca, { radius: 7, color: '#fff', weight: 2.5, fillColor: radio ? COLOR.cerrada : COLOR.ruta, fillOpacity: 1 }).addTo(c.marca)
  }, [marca, radio])

  // clics sobre el mapa
  useEffect(() => {
    const m = mapa.current
    if (!m) return
    const f = e => alClic && alClic([e.latlng.lat, e.latlng.lng])
    m.on('click', f)
    caja.current.style.cursor = modoClic ? 'crosshair' : ''
    return () => m.off('click', f)
  }, [alClic, modoClic])

  useEffect(() => { if (enfocar && mapa.current) mapa.current.flyTo(enfocar, 15, { duration: 0.6 }) }, [enfocar])

  // La posición va en línea (no solo en estilos.css): Leaflet revisa la posición del contenedor al crearse y, si la hoja
  // de estilos aún no se aplicó (pasa en Safari), le pone position: relative y el mapa queda con 0 px de alto.
  return <div ref={caja} className="mapa" style={{ position: 'absolute', top: 0, right: 0, bottom: 0, left: 0 }}
    role="application" aria-label="Mapa de Ciudad del Carmen" />
}
