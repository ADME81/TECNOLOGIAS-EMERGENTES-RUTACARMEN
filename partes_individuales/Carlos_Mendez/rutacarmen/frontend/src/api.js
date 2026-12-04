// Cliente de la API REST (SS7). Guarda la sesión en localStorage cuando está disponible.
const CLAVE = 'rutacarmen.sesion'

export function leerSesion() {
  try { return JSON.parse(localStorage.getItem(CLAVE)) } catch { return null }
}
export function guardarSesion(s) {
  try { s ? localStorage.setItem(CLAVE, JSON.stringify(s)) : localStorage.removeItem(CLAVE) } catch { /* sin almacenamiento */ }
}

export async function api(ruta, { metodo = 'GET', cuerpo, token, archivo, crudo } = {}) {
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  let body
  if (archivo) {
    body = new FormData()
    body.append('archivo', archivo)
  } else if (cuerpo !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(cuerpo)
  }
  const r = await fetch(`/api${ruta}`, { method: metodo, headers, body })
  if (crudo) {
    if (!r.ok) throw new Error(`No se pudo descargar (${r.status})`)
    return r.blob()
  }
  if (r.status === 204) return null
  const datos = await r.json().catch(() => ({}))
  if (!r.ok) {
    let msg = datos.detail
    if (Array.isArray(msg)) msg = msg.map(d => `${d.loc?.slice(-1)[0]}: ${d.msg}`).join('; ')
    throw new Error(msg || `Error ${r.status}`)
  }
  return datos
}

export const MODOS = {
  camiones: 'Red de camión urbano',
  personalizado: 'Personalizado',
}

export const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v) ? '—' : Number(v).toFixed(d))
