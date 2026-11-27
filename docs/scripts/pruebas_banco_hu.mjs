// Ejecuta el banco de 10 HU de PRUEBAS_EVALUACION_HU.md contra /api/v1/evaluate y compara
// la banda obtenida con la esperada. Escribe docs/pruebas/resultados/banco_hu.md
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const API = process.env.API_URL || 'http://localhost:8000/api/v1'
const aqui = path.dirname(fileURLToPath(import.meta.url))
const raiz = path.resolve(aqui, '..', '..')
const md = fs.readFileSync(path.join(raiz, 'PRUEBAS_EVALUACION_HU.md'), 'utf8')

// Tabla resumen: id → bandas esperadas
const esperadas = {}
for (const m of md.matchAll(/^\| \*\*(HU-\d+)\*\* \| ([^|]+)\|[^|]+\|([^|]+)\|([^|]+)\|/gm)) {
  esperadas[m[1]] = { titulo: m[2].trim(), banda: m[3].trim(), regla: m[4].trim() }
}

// Detalle: texto y criterios por sección
const secciones = md.split(/^### /m).slice(1)
const casos = []
for (const s of secciones) {
  const id = (s.match(/(HU-\d+)/) || [])[1]
  if (!id) continue
  const texto = (s.match(/```text\s*\n([\s\S]*?)```/) || [])[1]?.trim()
  const gherkin = (s.match(/```gherkin\s*\n([\s\S]*?)```/) || [])[1]?.trim()
  const criterios = gherkin
    ? gherkin.split(/\n\s*\n/).map((c) => c.replace(/\s*\n\s*/g, ' ').trim()).filter(Boolean)
    : []
  if (texto) casos.push({ id, texto, criterios })
}

const normal = (b) => b.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
const coincide = (obtenida, esperada) => {
  const o = normal(obtenida)
  const e = normal(esperada)
  if (o.startsWith('aprobada')) return e.includes('aprobada')
  if (o.startsWith('requiere')) return e.includes('revision')
  if (o.startsWith('rechazada')) return e.includes('rechazada')
  return false
}

const filas = []
let ok = 0
for (const c of casos) {
  const r = await fetch(`${API}/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ texto: c.texto, criterios: c.criterios }),
  })
  const j = await r.json()
  const e = esperadas[c.id] || { titulo: '', banda: '?', regla: '' }
  const reglas = (j.hallazgos || []).map((h) => h.id_regla).filter(Boolean)
  const pasa = r.status === 200 && coincide(j.banda || '', e.banda)
  if (pasa) ok++
  filas.push(`| ${c.id} | ${e.titulo} | ${e.banda} | ${r.status === 200 ? `${j.score_global} · ${j.banda}` : `HTTP ${r.status}`} | ${reglas.slice(0, 5).join(', ') || '—'} | ${pasa ? '✅' : '⚠️'} |`)
  console.log(pasa ? 'OK ' : 'DIF', c.id, j.score_global, j.banda, reglas.slice(0, 5).join(','))
}

const salida = `# Banco de 10 HU (PRUEBAS_EVALUACION_HU.md) contra el motor

Ejecutado: ${new Date().toLocaleString('es-CO')} · Rúbrica activa 2.0.0

**${ok} de ${casos.length} historias quedan en la banda esperada.**

| ID | Caso | Banda esperada | Puntaje y banda obtenidos | Reglas disparadas (máx. 5) | Coincide |
|---|---|---|---|---|:-:|
${filas.join('\n')}
`
fs.writeFileSync(path.join(raiz, 'docs', 'pruebas', 'resultados', 'banco_hu.md'), salida)
console.log(`\n${ok}/${casos.length}`)
