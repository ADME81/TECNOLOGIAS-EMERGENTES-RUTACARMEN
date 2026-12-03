import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Mapa from './Mapa.jsx'
import { api, fmt, guardarSesion, leerSesion, MODOS } from './api.js'

const VISTAS = [
  { id: 'explorar', nombre: 'Explorar', perfiles: null },
  { id: 'simular', nombre: 'Simular', perfiles: ['planeador', 'administrador'] },
  { id: 'comparar', nombre: 'Comparar', perfiles: null },
  { id: 'fallas', nombre: 'Fallas', perfiles: null },
  { id: 'ia', nombre: 'IA', perfiles: null },
  { id: 'admin', nombre: 'Administrar', perfiles: ['administrador'] },
]

const NOMBRE_IND = {
  longitud_km: ['Longitud de la red', 'km', 1],
  distancia_media_km: ['Distancia media entre puntos', 'km', 2],
  tolerancia_fallas: ['Tolerancia a fallas', 'de 0 a 1', 2],
  cobertura_pct: ['Cobertura a 500 m', '%', 1],
  costo_relativo: ['Longitud frente al árbol mínimo', '×', 2],
  eficiencia_relativa: ['Distancia frente a la red completa', '×', 2],
}

export default function App() {
  const [sesion, setSesion] = useState(leerSesion())
  const [vista, setVista] = useState('explorar')
  const [red, setRed] = useState(null)
  const [puntos, setPuntos] = useState([])
  const [rutas, setRutas] = useState([])
  const [escenarios, setEscenarios] = useState([])
  const [sel, setSel] = useState(null)            // escenario completo seleccionado
  const [cuadros, setCuadros] = useState([])      // historial para la animación
  const [cuadro, setCuadro] = useState(null)      // índice del cuadro visible (null = resultado final)
  const [marca, setMarca] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [falla, setFalla] = useState(null)
  const [verRutas, setVerRutas] = useState(true)
  const [sugerencias, setSugerencias] = useState(null)
  const [ciudad, setCiudad] = useState(null)        // cifras del INEGI (ITER 2020) de Ciudad del Carmen
  const token = sesion?.token
  const perfil = sesion?.usuario?.perfil || 'visitante'
  const puede = p => !p || p.includes(perfil)

  const notificar = (texto, tipo = 'ok') => { setAviso({ texto, tipo }); setTimeout(() => setAviso(null), 4500) }

  const cargarEscenarios = useCallback(() => api('/escenarios', { token }).then(setEscenarios).catch(e => notificar(e.message, 'error')), [token])
  const cargarPuntos = useCallback(() => api(`/puntos${perfil === 'administrador' ? '?todos=true' : ''}`, { token }).then(setPuntos), [token, perfil])
  const cargarRutas = useCallback(() => api('/rutas').then(setRutas), [])

  useEffect(() => { api('/red').then(setRed).catch(() => notificar('No se pudo cargar la red vial. Revisa que la API esté en línea.', 'error')) }, [])
  useEffect(() => { cargarEscenarios(); cargarPuntos(); cargarRutas() }, [cargarEscenarios, cargarPuntos, cargarRutas])
  useEffect(() => { api('/ciudad').then(setCiudad).catch(() => setCiudad(null)) }, [])

  const abrir = useCallback(async id => {
    if (!id) { setSel(null); setCuadros([]); setCuadro(null); return }
    const e = await api(`/escenarios/${id}`, { token })
    setSel(e); setFalla(null); setMarca(null); setCuadro(null); setSugerencias(null)
    setCuadros(e.estado === 'terminado' ? await api(`/escenarios/${id}/iteraciones`, { token }) : [])
  }, [token])

  useEffect(() => { if (!sel && escenarios.length) abrir(escenarios.find(e => e.estado === 'terminado')?.id) }, [escenarios]) // eslint-disable-line

  const salir = () => { guardarSesion(null); setSesion(null); setVista('explorar') }
  const entrar = s => { guardarSesion(s); setSesion(s); notificar(`Sesión iniciada como ${s.usuario.nombre}`) }

  // qué conductividad se pinta: un cuadro de la animación o el resultado final podado
  const enAnimacion = cuadro !== null && cuadros[cuadro]
  const conductividad = enAnimacion ? cuadros[cuadro].D : sel?.conductividad
  const aristasRed = enAnimacion ? null : sel?.aristas

  const modoClic = vista === 'explorar' && sel ? 'distancia' : vista === 'fallas' && sel ? 'falla' : vista === 'admin' ? 'punto' : null
  const [radio, setRadio] = useState(200)
  const alClic = useCallback(async ll => {
    if (!modoClic) return
    setMarca(ll)
    if (modoClic === 'distancia') {
      try { const d = await api(`/escenarios/${sel.id}/distancia?lat=${ll[0]}&lon=${ll[1]}`, { token }); setMarca(ll); setFalla(null); notificar(d.dentro_de_500m ? `La red pasa a ${Math.round(d.distancia_m)} m de este punto.` : `La red pasa a ${Math.round(d.distancia_m)} m: fuera del radio de 500 m.`, d.dentro_de_500m ? 'ok' : 'alerta') }
      catch (e) { notificar(e.message, 'error') }
    }
  }, [modoClic, sel, token])

  return (
    <div className={`app ${vista === 'comparar' ? 'ancha' : ''}`}>
      <aside className="panel">
        <header className="marca">
          <h1>RutaCarmen</h1>
          <p>Red de camión urbano para Ciudad del Carmen diseñada con el modelo del moho <i>Physarum polycephalum</i> e inteligencia artificial.</p>
        </header>
        <nav className="vistas" aria-label="Secciones">
          {VISTAS.filter(v => puede(v.perfiles)).map(v => (
            <button key={v.id} className={vista === v.id ? 'activa' : ''} aria-current={vista === v.id} onClick={() => { setVista(v.id); setMarca(null); setFalla(null); if (v.id !== 'ia') setSugerencias(null) }}>{v.nombre}</button>
          ))}
        </nav>
        <div className="contenido">
          {vista === 'explorar' && <Explorar {...{ escenarios, sel, abrir, token, perfil, notificar, cargarEscenarios, marca, ciudad }} />}
          {vista === 'simular' && <Simular {...{ token, abrir, cargarEscenarios, notificar, puntos, setVista }} />}
          {vista === 'comparar' && <Comparar {...{ escenarios, token, notificar, abrir }} />}
          {vista === 'fallas' && <Fallas {...{ escenarios, sel, abrir, token, perfil, marca, radio, setRadio, falla, setFalla, notificar }} />}
          {vista === 'ia' && <IA {...{ escenarios, sel, abrir, token, perfil, notificar, sugerencias, setSugerencias }} />}
          {vista === 'admin' && <Administrar {...{ token, puntos, cargarPuntos, rutas, cargarRutas, notificar, marca, setMarca }} />}
        </div>
        <Cuenta {...{ sesion, entrar, salir, notificar }} />
      </aside>

      <main className="lienzo">
        <Mapa red={red} puntos={puntos} conductividad={conductividad} aristasRed={aristasRed}
          rutas={verRutas ? rutas : []} cerradas={falla?.aristas_cerradas} criticas={falla ? falla.aristas_criticas : null}
          marca={marca} radio={vista === 'fallas' ? radio : null} modoClic={modoClic} alClic={alClic}
          sugerencias={sugerencias?.sugerencias} />
        {sel && cuadros.length > 1 && <Reproductor {...{ cuadros, cuadro, setCuadro, sel }} />}
        <div className="leyenda">
          <span><i className="l-red" />Red propuesta</span>
          {rutas.length > 0 && <label><input type="checkbox" checked={verRutas} onChange={e => setVerRutas(e.target.checked)} /><i className="l-ruta" />Rutas actuales</label>}
          <span><i className="l-punto" />Punto de demanda</span>
          {falla && <span><i className="l-falla" />Tramo cerrado</span>}
          {sugerencias?.sugerencias?.length > 0 && <span><i className="l-ia" />Parada sugerida por IA</span>}
        </div>
        {modoClic && <p className="pista">{{ distancia: 'Haz clic en el mapa para medir qué tan cerca pasa la red.', falla: 'Haz clic en el mapa para marcar la zona inundada.', punto: 'Haz clic en el mapa para ubicar un punto de demanda nuevo.' }[modoClic]}</p>}
        {aviso && <div className={`aviso ${aviso.tipo}`} role="status">{aviso.texto}</div>}
      </main>
    </div>
  )
}

function Indicadores({ ind }) {
  if (!ind) return null
  return (
    <dl className="indicadores">
      {Object.entries(NOMBRE_IND).map(([k, [n, u, d]]) => ind[k] !== undefined && ind[k] !== null && (
        <div key={k}><dt>{n}</dt><dd>{fmt(ind[k], d)}<small>{u}</small></dd></div>
      ))}
    </dl>
  )
}

function SelectorEscenario({ escenarios, sel, abrir, soloTerminados = true }) {
  return (
    <label className="campo">Escenario
      <select value={sel?.id || ''} onChange={e => abrir(Number(e.target.value) || null)}>
        <option value="">Elige un escenario</option>
        {escenarios.filter(e => !soloTerminados || e.estado === 'terminado').map(e => <option key={e.id} value={e.id}>{e.nombre}{e.publicado ? '' : ' (borrador)'}</option>)}
      </select>
    </label>
  )
}

// Cifras de Ciudad del Carmen del Censo 2020 (INEGI, ITER): por qué hace falta transporte público
function CiudadINEGI({ ciudad }) {
  if (!ciudad) return null
  const n = v => (v === null || v === undefined ? '—' : v.toLocaleString('es-MX'))
  return (
    <div className="ciudad">
      <b>Ciudad del Carmen en cifras</b>
      <dl className="indicadores">
        <div><dt>Habitantes</dt><dd>{n(ciudad.poblacion)}</dd></div>
        <div><dt>Viviendas sin automóvil</dt><dd>{fmt(ciudad.pct_viviendas_sin_auto, 1)}<small>%</small></dd></div>
        <div><dt>Viviendas habitadas</dt><dd>{n(ciudad.viviendas_habitadas)}</dd></div>
        <div><dt>Adultos de 65 años o más</dt><dd>{n(ciudad.adultos_mayores)}</dd></div>
      </dl>
      <small>INEGI, Censo 2020 (ITER).{ciudad.validacion?.coincide ? ' El total coincide con la suma de los 54 AGEB que usa el modelo.' : ''}</small>
    </div>
  )
}

// Acceso a la página de presentación del proyecto: solo se muestra y solo responde con perfil de administrador.
function Presentacion({ token, notificar }) {
  const [info, setInfo] = useState(null)
  useEffect(() => { api('/presentacion/info', { token }).then(setInfo).catch(() => setInfo({ disponible: false })) }, [token])
  const abrirPresentacion = async () => {
    const ventana = window.open('', '_blank')   // se abre antes de la descarga para que el navegador no la bloquee
    try {
      const b = await api('/presentacion', { token, crudo: true })
      const url = URL.createObjectURL(new Blob([b], { type: 'text/html' }))
      if (ventana) ventana.location.href = url; else window.location.href = url
    } catch (err) { if (ventana) ventana.close(); notificar(err.message, 'error') }
  }
  if (!info) return null
  return (
    <div className="presentacion">
      <div><b>Presentación del proyecto</b><small>{info.disponible ? `Plan, archivos, sistema funcionando y consola · ${info.tamano_kb} KB · solo administradores` : 'No está instalada en docs/presentacion/rutacarmen.html'}</small></div>
      <button onClick={abrirPresentacion} disabled={!info.disponible}>Abrir</button>
    </div>
  )
}

function Explorar({ escenarios, sel, abrir, token, perfil, notificar, cargarEscenarios, marca, ciudad }) {
  const [opiniones, setOpiniones] = useState([])
  const [texto, setTexto] = useState('')
  const [val, setVal] = useState(4)
  useEffect(() => { if (sel) api(`/escenarios/${sel.id}/opiniones`, { token }).then(setOpiniones).catch(() => setOpiniones([])) }, [sel, token])
  const opinar = async e => {
    e.preventDefault()
    try { await api(`/escenarios/${sel.id}/opiniones`, { metodo: 'POST', cuerpo: { valoracion: val, texto }, token }); setTexto(''); setOpiniones(await api(`/escenarios/${sel.id}/opiniones`)); notificar('Opinión enviada') }
    catch (err) { notificar(err.message, 'error') }
  }
  const publicar = async p => { await api(`/escenarios/${sel.id}?publicado=${p}`, { metodo: 'PATCH', token }); await cargarEscenarios(); abrir(sel.id); notificar(p ? 'Escenario publicado' : 'Escenario retirado') }
  const pdf = async () => {
    try { const b = await api(`/escenarios/${sel.id}/reporte.pdf`, { token, crudo: true }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `RutaCarmen_escenario_${sel.id}.pdf`; a.click() }
    catch (err) { notificar(err.message, 'error') }
  }
  return (
    <section>
      {perfil === 'administrador' && <Presentacion {...{ token, notificar }} />}
      <CiudadINEGI ciudad={ciudad} />
      <SelectorEscenario {...{ escenarios, sel, abrir }} />
      {sel && <>
        <p className="resumen">{MODOS[sel.modo]} · {sel.iteraciones} iteraciones{sel.convergio ? ', convergió' : ', sin converger'}{sel.reparada ? ' · reconectada tras la poda' : ''}</p>
        <Indicadores ind={sel.indicadores} />
        <p className="nota">Haz clic en el mapa para saber a cuántos metros pasa la red de tu casa.{marca ? '' : ''}</p>
        {perfil !== 'ciudadano' && perfil !== 'visitante' && (
          <div className="acciones">
            <button onClick={pdf}>Descargar reporte PDF</button>
            <button className="secundario" onClick={() => publicar(!sel.publicado)}>{sel.publicado ? 'Retirar publicación' : 'Publicar para la ciudadanía'}</button>
          </div>
        )}
        <h2>Opiniones</h2>
        {sel.publicado && token && (
          <form className="opinion" onSubmit={opinar}>
            <label className="campo">Valoración
              <select value={val} onChange={e => setVal(Number(e.target.value))}>{[5, 4, 3, 2, 1].map(v => <option key={v} value={v}>{v} de 5</option>)}</select>
            </label>
            <label className="campo">Comentario<textarea required minLength={3} value={texto} onChange={e => setTexto(e.target.value)} placeholder="¿Te serviría esta red? ¿Qué colonia falta?" /></label>
            <button>Enviar opinión</button>
          </form>
        )}
        {!token && <p className="nota">Inicia sesión para opinar sobre este escenario.</p>}
        <ul className="opiniones">
          {opiniones.map(o => <li key={o.id}><strong>{o.autor}</strong> · {o.valoracion}/5<p>{o.texto}</p></li>)}
          {!opiniones.length && <li className="vacio">Nadie ha opinado todavía.</li>}
        </ul>
      </>}
    </section>
  )
}

function Simular({ token, abrir, cargarEscenarios, notificar, puntos, setVista }) {
  const [nombre, setNombre] = useState('')
  const [modo, setModo] = useState('camiones')
  const [p, setP] = useState({ mu: 1.8, I0: 2, iteraciones: 400, dt: 0.25, umbral: 0.05, semilla: 42 })
  const [estado, setEstado] = useState(null)
  const timer = useRef(null)
  useEffect(() => () => clearInterval(timer.current), [])
  const lanzar = async e => {
    e.preventDefault()
    try {
      const r = await api('/escenarios', { metodo: 'POST', token, cuerpo: { nombre, modo, parametros: modo === 'personalizado' ? p : {} } })
      setEstado({ id: r.id, estado: 'pendiente', avance: 0 })
      timer.current = setInterval(async () => {
        const s = await api(`/escenarios/${r.id}`, { token })
        setEstado(s)
        if (s.estado === 'terminado' || s.estado === 'error') {
          clearInterval(timer.current)
          await cargarEscenarios()
          if (s.estado === 'terminado') { notificar(`«${s.nombre}» terminó en ${s.iteraciones} iteraciones`); abrir(r.id); setVista('explorar') }
          else notificar(s.mensaje, 'error')
        }
      }, 700)
    } catch (err) { notificar(err.message, 'error') }
  }
  const campo = (k, etiqueta, paso, min, max) => (
    <label className="campo corto">{etiqueta}<input type="number" step="any" min={min} max={max} value={p[k]} onChange={e => setP({ ...p, [k]: Number(e.target.value) })} /></label>
  )
  return (
    <form onSubmit={lanzar}>
      <p className="nota">La simulación usa los {puntos.length} puntos de demanda activos como fuentes de alimento del moho.</p>
      <label className="campo">Nombre del escenario<input required minLength={2} value={nombre} onChange={e => setNombre(e.target.value)} placeholder="Camión urbano, propuesta 2" /></label>
      <fieldset className="modos">
        <legend>Tipo de red</legend>
        {Object.entries(MODOS).map(([k, v]) => (
          <label key={k} className={modo === k ? 'elegido' : ''}><input type="radio" name="modo" value={k} checked={modo === k} onChange={() => setModo(k)} />
            <strong>{v}</strong>
            <span>{{ camiones: 'La propuesta: más cobertura y caminos de respaldo ante inundaciones.', personalizado: 'Tú ajustas los parámetros del modelo.' }[k]}</span>
          </label>
        ))}
      </fieldset>
      {modo === 'personalizado' && (
        <div className="parametros">
          {campo('mu', 'μ (competencia)', 0.1, 0.5, 4)}
          {campo('I0', 'I₀ (flujo)', 0.1, 0.05, 50)}
          {campo('iteraciones', 'Iteraciones máx.', 10, 10, 3000)}
          {campo('dt', 'Paso dt', 0.05, 0.01, 1)}
          {campo('umbral', 'Umbral de poda', 0.01, 0.01, 0.99)}
          {campo('semilla', 'Semilla', 1, 0, 99999)}
          <p className="nota">μ alto y I₀ bajo producen redes cortas; μ bajo e I₀ alto, redes con más caminos alternos.</p>
        </div>
      )}
      <button disabled={estado && !['terminado', 'error'].includes(estado.estado)}>Ejecutar simulación</button>
      {estado && !['terminado', 'error'].includes(estado.estado) && (
        <div className="progreso" role="progressbar" aria-valuenow={Math.round(estado.avance * 100)} aria-valuemin={0} aria-valuemax={100}>
          <div style={{ width: `${Math.max(4, estado.avance * 100)}%` }} /><span>{estado.estado === 'pendiente' ? 'En cola' : `Simulando… ${Math.round(estado.avance * 100)} % del máximo de iteraciones`}</span>
        </div>
      )}
    </form>
  )
}

function Comparar({ escenarios, token, notificar, abrir }) {
  const terminados = escenarios.filter(e => e.estado === 'terminado')
  const [ids, setIds] = useState(() => terminados.slice(0, 2).map(e => e.id))
  const [filas, setFilas] = useState(null)
  useEffect(() => {
    if (!ids.length) { setFilas(null); return }
    api(`/comparacion?ids=${ids.join(',')}`, { token }).then(setFilas).catch(e => notificar(e.message, 'error'))
  }, [ids.join(','), token]) // eslint-disable-line
  const alternar = id => setIds(ids.includes(id) ? ids.filter(x => x !== id) : [...ids, id])
  return (
    <section>
      <fieldset className="lista-check"><legend>Escenarios a comparar</legend>
        {terminados.map(e => <label key={e.id}><input type="checkbox" checked={ids.includes(e.id)} onChange={() => alternar(e.id)} />{e.nombre}</label>)}
      </fieldset>
      {filas && (
        <div className="tabla-scroll">
          <table className="comparativa">
            <thead><tr><th>Indicador</th>{filas.map((f, i) => <th key={i} className={f.tipo}>{f.nombre}</th>)}</tr></thead>
            <tbody>
              {Object.entries(NOMBRE_IND).map(([k, [n, u, d]]) => (
                <tr key={k}><th>{n} <small>{u}</small></th>{filas.map((f, i) => <td key={i}>{fmt(f.indicadores?.[k], d)}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="nota">El árbol mínimo es la red más corta que une todos los puntos; la red vial completa da la menor distancia posible. Una buena propuesta queda cerca del primero en longitud y cerca del segundo en distancia.</p>
      {filas && filas.filter(f => f.tipo === 'escenario').map(f => <button key={f.id} className="enlace" onClick={() => abrir(f.id)}>Ver «{f.nombre}» en el mapa</button>)}
    </section>
  )
}

function Fallas({ escenarios, sel, abrir, token, perfil, marca, radio, setRadio, falla, setFalla, notificar }) {
  const [guardadas, setGuardadas] = useState([])
  const [desc, setDesc] = useState('')
  useEffect(() => { if (sel) api(`/escenarios/${sel.id}/fallas`, { token }).then(setGuardadas) }, [sel, token, falla])
  const simular = async () => {
    try { setFalla(await api(`/escenarios/${sel.id}/falla`, { metodo: 'POST', token, cuerpo: { lat: marca[0], lon: marca[1], radio_m: radio, descripcion: desc || `Zona inundada de ${radio} m` } })) }
    catch (e) { notificar(e.message, 'error') }
  }
  return (
    <section>
      {perfil === 'administrador' && <Presentacion {...{ token, notificar }} />}
      <SelectorEscenario {...{ escenarios, sel, abrir }} />
      <label className="campo">Radio de la zona inundada: {radio} m<input type="range" min={50} max={800} step={25} value={radio} onChange={e => setRadio(Number(e.target.value))} /></label>
      {perfil !== 'ciudadano' && perfil !== 'visitante' && <label className="campo">Descripción (opcional)<input value={desc} onChange={e => setDesc(e.target.value)} placeholder="Inundación en Av. Periférica" /></label>}
      <button disabled={!sel || !marca} onClick={simular}>{marca ? 'Simular la falla' : 'Marca la zona en el mapa'}</button>
      {falla && (
        <div className={`resultado-falla ${falla.puntos_desconectados ? 'grave' : 'leve'}`}>
          <h2>{falla.puntos_desconectados ? `${falla.puntos_desconectados} puntos quedan sin conexión` : 'La red sigue conectada'}</h2>
          <dl className="indicadores">
            <div><dt>Tramos cerrados</dt><dd>{falla.aristas_cerradas.length}</dd></div>
            <div><dt>Aumento de la distancia media</dt><dd>{falla.aumento_distancia_pct === null ? '—' : `${fmt(falla.aumento_distancia_pct, 1)}`}<small>%</small></dd></div>
            <div><dt>Cobertura perdida</dt><dd>{fmt(falla.cobertura_perdida_pct, 1)}<small>%</small></dd></div>
            <div><dt>Tramos críticos restantes</dt><dd>{falla.aristas_criticas.length}</dd></div>
          </dl>
          <p className="nota">Los tramos punteados son críticos: si alguno falla, la red se divide.</p>
        </div>
      )}
      {guardadas.length > 0 && <><h2>Fallas registradas</h2>
        <ul className="opiniones">{guardadas.map(g => <li key={g.id}><button className="enlace" onClick={() => setFalla(g.resultado)}>{g.descripcion || `Falla ${g.id}`}</button><p>{g.resultado.puntos_desconectados} puntos desconectados</p></li>)}</ul></>}
    </section>
  )
}

function Administrar({ token, puntos, cargarPuntos, rutas, cargarRutas, notificar, marca, setMarca }) {
  const [editando, setEditando] = useState(null)
  const [usuarios, setUsuarios] = useState([])
  const archivo = useRef(null)
  useEffect(() => { api('/usuarios', { token }).then(setUsuarios) }, [token])
  useEffect(() => { if (marca && (!editando || editando.id === undefined)) setEditando(e => ({ nombre: e?.nombre || '', tipo: e?.tipo || 'colonia', peso: e?.peso || 1, fuente: e?.fuente || 'ubicado en el mapa', activo: true, lat: marca[0], lon: marca[1] })) }, [marca]) // eslint-disable-line
  const guardar = async e => {
    e.preventDefault()
    try {
      const cuerpo = { ...editando, lat: Number(editando.lat), lon: Number(editando.lon), peso: Number(editando.peso) }
      await api(editando.id ? `/puntos/${editando.id}` : '/puntos', { metodo: editando.id ? 'PUT' : 'POST', token, cuerpo })
      notificar(editando.id ? 'Punto actualizado' : 'Punto agregado'); setEditando(null); setMarca(null); cargarPuntos()
    } catch (err) { notificar(err.message, 'error') }
  }
  const borrar = async () => { await api(`/puntos/${editando.id}`, { metodo: 'DELETE', token }); notificar('Punto eliminado'); setEditando(null); cargarPuntos() }
  const importar = async () => {
    try { const r = await api('/rutas/importar', { metodo: 'POST', token, archivo: archivo.current.files[0] }); notificar(`Rutas importadas: ${r.importadas.join(', ')}`); cargarRutas() }
    catch (err) { notificar(err.message, 'error') }
  }
  const perfilDe = async (u, perfil) => { try { await api(`/usuarios/${u.id}`, { metodo: 'PATCH', token, cuerpo: { perfil } }); setUsuarios(await api('/usuarios', { token })) } catch (e) { notificar(e.message, 'error') } }
  return (
    <section>
      <h2>Puntos de demanda</h2>
      {editando ? (
        <form onSubmit={guardar} className="editor">
          <label className="campo">Nombre<input required value={editando.nombre} onChange={e => setEditando({ ...editando, nombre: e.target.value })} /></label>
          <div className="fila">
            <label className="campo">Tipo<select value={editando.tipo} onChange={e => setEditando({ ...editando, tipo: e.target.value })}><option value="colonia">Colonia</option><option value="equipamiento">Equipamiento</option><option value="acceso">Acceso</option></select></label>
            <label className="campo">Peso (población)<input type="number" min="0.01" step="any" value={editando.peso} onChange={e => setEditando({ ...editando, peso: e.target.value })} /></label>
          </div>
          <div className="fila">
            <label className="campo">Latitud<input type="number" step="any" value={editando.lat} onChange={e => setEditando({ ...editando, lat: e.target.value })} /></label>
            <label className="campo">Longitud<input type="number" step="any" value={editando.lon} onChange={e => setEditando({ ...editando, lon: e.target.value })} /></label>
          </div>
          <label className="campo">Fuente del dato<input value={editando.fuente} onChange={e => setEditando({ ...editando, fuente: e.target.value })} placeholder="INEGI, Censo 2020, AGEB …" /></label>
          <label className="check"><input type="checkbox" checked={editando.activo} onChange={e => setEditando({ ...editando, activo: e.target.checked })} />Usar en las simulaciones</label>
          <div className="acciones"><button>Guardar punto</button><button type="button" className="secundario" onClick={() => { setEditando(null); setMarca(null) }}>Cancelar</button>{editando.id && <button type="button" className="peligro" onClick={borrar}>Eliminar</button>}</div>
        </form>
      ) : <p className="nota">Haz clic en el mapa para agregar un punto, o elige uno de la lista para editarlo.</p>}
      <ul className="puntos">{puntos.map(p => <li key={p.id} className={p.activo ? '' : 'inactivo'}><button className="enlace" onClick={() => setEditando(p)}>{p.nombre}</button><span>{p.peso}</span></li>)}</ul>

      <h2>Rutas actuales</h2>
      <p className="nota">Archivo CSV con las columnas ruta, orden, lat, lon, capturado en campo.</p>
      <div className="acciones"><input ref={archivo} type="file" accept=".csv,text/csv" aria-label="Archivo CSV de rutas" /><button onClick={importar}>Importar rutas</button></div>
      <ul className="puntos">{rutas.map(r => <li key={r.id}>{r.nombre}<button className="enlace peligro" onClick={async () => { await api(`/rutas/${r.id}`, { metodo: 'DELETE', token }); cargarRutas() }}>Quitar</button></li>)}
        {!rutas.length && <li className="vacio">Aún no hay rutas capturadas.</li>}</ul>

      <h2>Usuarios</h2>
      <ul className="puntos">{usuarios.map(u => <li key={u.id}><span>{u.nombre}<small>{u.correo}</small></span>
        <select aria-label={`Perfil de ${u.nombre}`} value={u.perfil} onChange={e => perfilDe(u, e.target.value)}><option value="ciudadano">Ciudadano</option><option value="planeador">Planeador</option><option value="administrador">Administrador</option></select></li>)}</ul>
    </section>
  )
}

function Cuenta({ sesion, entrar, salir, notificar }) {
  const [abierto, setAbierto] = useState(false)
  const [registro, setRegistro] = useState(false)
  const [f, setF] = useState({ correo: '', clave: '', nombre: '' })
  if (sesion) return (
    <footer className="cuenta"><span>{sesion.usuario.nombre}<small>{sesion.usuario.correo} · {{ ciudadano: 'ciudadano', planeador: 'planeador', administrador: 'administrador' }[sesion.usuario.perfil]}</small></span><button className="secundario" onClick={salir}>Cerrar sesión</button></footer>
  )
  const enviar = async e => {
    e.preventDefault()
    try { entrar(await api(registro ? '/auth/registro' : '/auth/login', { metodo: 'POST', cuerpo: registro ? f : { correo: f.correo, clave: f.clave } })); setAbierto(false) }
    catch (err) { notificar(err.message, 'error') }
  }
  return (
    <footer className="cuenta">
      {!abierto ? <><span>Consultas como visitante<small>Inicia sesión para opinar o simular</small></span><button onClick={() => setAbierto(true)}>Iniciar sesión</button></> : (
        <form onSubmit={enviar} className="acceso">
          {registro && <label className="campo">Nombre<input required minLength={2} value={f.nombre} onChange={e => setF({ ...f, nombre: e.target.value })} /></label>}
          <label className="campo">Correo<input type="email" required value={f.correo} onChange={e => setF({ ...f, correo: e.target.value })} /></label>
          <label className="campo">Contraseña<input type="password" required minLength={registro ? 8 : 1} value={f.clave} onChange={e => setF({ ...f, clave: e.target.value })} /></label>
          <div className="acciones"><button>{registro ? 'Crear cuenta' : 'Iniciar sesión'}</button><button type="button" className="enlace" onClick={() => setRegistro(!registro)}>{registro ? 'Ya tengo cuenta' : 'Crear una cuenta'}</button><button type="button" className="enlace" onClick={() => setAbierto(false)}>Cancelar</button></div>
        </form>
      )}
    </footer>
  )
}

function Reproductor({ cuadros, cuadro, setCuadro, sel }) {
  const [jugando, setJugando] = useState(false)
  const [vel, setVel] = useState(1)
  useEffect(() => { setJugando(false) }, [sel?.id])
  useEffect(() => {
    if (!jugando) return
    const t = setInterval(() => setCuadro(c => {
      const sig = (c === null ? 0 : c) + 1
      if (sig >= cuadros.length) { setJugando(false); return null }
      return sig
    }), 160 / vel)
    return () => clearInterval(t)
  }, [jugando, vel, cuadros.length, setCuadro])
  const it = cuadro === null ? sel.iteraciones : cuadros[cuadro].it
  const reducido = useMemo(() => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches, [])
  return (
    <div className="reproductor" aria-label="Animación del crecimiento de la red">
      <button onClick={() => { if (cuadro === null) setCuadro(0); setJugando(!jugando) }} aria-label={jugando ? 'Pausar' : 'Reproducir'}>{jugando ? '❚❚' : '▶'}</button>
      <input type="range" min={0} max={cuadros.length} value={cuadro === null ? cuadros.length : cuadro}
        onChange={e => { setJugando(false); const v = Number(e.target.value); setCuadro(v >= cuadros.length ? null : v) }} aria-label="Iteración" />
      <span className="it">{cuadro === null ? `Red final podada · ${it} iteraciones` : `Iteración ${it}`}</span>
      <select value={vel} onChange={e => setVel(Number(e.target.value))} aria-label="Velocidad">{[0.5, 1, 2, 4].map(v => <option key={v} value={v}>{v}×</option>)}</select>
      {reducido && <span className="sr">Animación disponible paso a paso con el control deslizante.</span>}
    </div>
  )
}

const PREGUNTAS = ['¿Qué tan buena es esta red?', '¿Qué pasa si se inunda una calle?', '¿Llega cerca de mi colonia?', '¿Dónde convendría agregar paradas?']

function IA({ escenarios, sel, abrir, token, perfil, notificar, sugerencias, setSugerencias }) {
  const [k, setK] = useState(5)
  const [cargando, setCargando] = useState(false)
  const [pregunta, setPregunta] = useState('')
  const [chat, setChat] = useState([])
  useEffect(() => { setChat([]) }, [sel?.id])
  const puedeRecomendar = perfil === 'planeador' || perfil === 'administrador'
  const recomendar = async () => {
    setCargando(true)
    try { setSugerencias(await api(`/escenarios/${sel.id}/recomendaciones?k=${k}`, { token })) }
    catch (e) { notificar(e.message, 'error') } finally { setCargando(false) }
  }
  const preguntar = async texto => {
    const q = (texto ?? pregunta).trim()
    if (q.length < 3) return
    setPregunta(''); setChat(c => [...c, { yo: q }])
    try { const r = await api(`/escenarios/${sel.id}/asistente`, { metodo: 'POST', cuerpo: { pregunta: q }, token }); setChat(c => [...c, r]) }
    catch (e) { notificar(e.message, 'error') }
  }
  return (
    <section>
      <SelectorEscenario {...{ escenarios, sel, abrir }} />
      {sel && <>
        <h2>Recomendador de paradas</h2>
        <p className="nota">Aprendizaje automático (k-means): agrupa las esquinas que quedan a más de 500 m de la red, pesadas por su población del Censo 2020 del INEGI, y propone dónde agregar puntos de demanda.</p>
        {puedeRecomendar ? <div className="acciones">
          <label className="campo">Paradas a sugerir
            <select value={k} onChange={e => setK(Number(e.target.value))}>{[3, 4, 5, 6, 8, 10].map(v => <option key={v} value={v}>{v}</option>)}</select>
          </label>
          <button onClick={recomendar} disabled={cargando}>{cargando ? 'Calculando…' : 'Recomendar con IA'}</button>
        </div> : <p className="nota">Inicia sesión como planeador para usar el recomendador.</p>}
        {sugerencias && <>
          <p className="resumen">{sugerencias.poblacion_sin_cobertura.toLocaleString('es-MX')} habitantes viven a más de 500 m de la red (cobertura de población {fmt(sugerencias.cobertura_poblacion_pct, 1)} %).</p>
          <ol className="sugerencias">
            {sugerencias.sugerencias.map(s => <li key={s.nodo}><strong>{s.calle || `Esquina ${s.nodo}`}</strong><br />cubriría a {s.poblacion_que_cubriria.toLocaleString('es-MX')} personas · zona de {s.esquinas_zona} esquinas</li>)}
          </ol>
        </>}
        <h2>Pregúntale al asistente</h2>
        <div className="chips">{PREGUNTAS.map(q => <button key={q} className="secundario" onClick={() => preguntar(q)}>{q}</button>)}</div>
        <ul className="chat">
          {chat.map((m, i) => m.yo ? <li key={i} className="yo">{m.yo}</li> : <li key={i} className="ia">{m.respuesta}<small>{m.fuente === 'modelo de lenguaje' ? `Modelo de lenguaje (${m.modelo})` : 'Explicador local'}{m.nota ? ` · ${m.nota}` : ''}</small></li>)}
        </ul>
        <form className="opinion" onSubmit={e => { e.preventDefault(); preguntar() }}>
          <label className="campo">Tu pregunta<input value={pregunta} maxLength={500} onChange={e => setPregunta(e.target.value)} placeholder="¿Por qué esta red y no otra?" /></label>
          <button>Preguntar</button>
        </form>
      </>}
    </section>
  )
}
