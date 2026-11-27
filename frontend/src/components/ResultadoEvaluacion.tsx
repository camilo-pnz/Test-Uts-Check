import React from 'react'
import { AlertCircle, ArrowUp, CheckCircle2, ChevronDown, XCircle } from 'lucide-react'
import type { EvaluationResult, EvaluateStoryWithAIResponse, FindingItem } from '../types'

// ─── Bandas de calidad ──────────────────────────────────────────────────────

type Banda = 'aprobada' | 'revision' | 'rechazada'

const bandaDePuntaje = (puntaje: number): Banda =>
  puntaje >= 80 ? 'aprobada' : puntaje >= 60 ? 'revision' : 'rechazada'

const BANDAS: Record<
  Banda,
  { nombre: string; veredicto: string; chip: string; Icono: typeof CheckCircle2 }
> = {
  aprobada: {
    nombre: 'Aprobada',
    veredicto: 'Lista para guardar.',
    chip: 'bg-oliva-fondo text-oliva',
    Icono: CheckCircle2,
  },
  revision: {
    nombre: 'Requiere revisión',
    veredicto: 'Casi lista.',
    chip: 'bg-ocre-fondo text-ocre',
    Icono: AlertCircle,
  },
  rechazada: {
    nombre: 'Rechazada',
    veredicto: 'Todavía necesita trabajo.',
    chip: 'bg-arcilla-fondo text-arcilla',
    Icono: XCircle,
  },
}

const DIMENSIONES: Record<string, string> = {
  estructura: 'Estructura',
  claridad: 'Claridad',
  atomicidad: 'Atomicidad',
  estimabilidad: 'Estimabilidad',
  criterios_ac: 'Criterios de aceptación',
}

const ORDEN_SEVERIDAD: Record<string, number> = { CRÍTICO: 0, MAYOR: 1, MENOR: 2 }

const MAX_ACCIONES = 3

// ─── Plan de mejora: hallazgos ordenados por lo que restan al puntaje ───────

interface Accion {
  hallazgo: FindingItem
  puntos: number
  /** Veces que la misma regla aparece (por ejemplo, en varios criterios). */
  veces: number
}

function ordenarPorImpacto(result: EvaluationResult): Accion[] {
  const impactoGlobal = new Map<string, number>()
  for (const dimension of result.explicacion?.dimensiones ?? []) {
    for (const regla of dimension.reglas_aplicadas) {
      impactoGlobal.set(
        regla.id_regla,
        (impactoGlobal.get(regla.id_regla) ?? 0) + Math.abs(regla.impacto_global)
      )
    }
  }
  const porRegla = new Map<string, Accion>()
  for (const hallazgo of result.hallazgos) {
    const previa = porRegla.get(hallazgo.id_regla)
    if (previa) {
      previa.veces += 1
    } else {
      porRegla.set(hallazgo.id_regla, {
        hallazgo,
        puntos: impactoGlobal.get(hallazgo.id_regla) ?? 0,
        veces: 1,
      })
    }
  }
  return [...porRegla.values()]
    .sort(
      (a, b) =>
        b.puntos - a.puntos ||
        (ORDEN_SEVERIDAD[a.hallazgo.severidad] ?? 3) - (ORDEN_SEVERIDAD[b.hallazgo.severidad] ?? 3)
    )
}

// ─── Lectura marcada: la historia separada en rol, acción y beneficio ───────

interface Lectura {
  rol: string | null
  accion: string | null
  beneficio: string | null
}

const limpiar = (fragmento: string) => fragmento.trim().replace(/[,;]\s*$/, '')

function leerHistoria(texto: string): Lectura {
  const original = texto.trim()
  const inicioAccion = original.search(/\b(quiero|necesito|deseo|quisiera)\b/i)
  const empiezaConRol = /^como\b/i.test(original)

  if (inicioAccion === -1) {
    return { rol: empiezaConRol ? limpiar(original) : null, accion: null, beneficio: null }
  }

  const antes = original.slice(0, inicioAccion)
  const resto = original.slice(inicioAccion)
  const inicioBeneficio = resto.search(/\s(para|a fin de|con el fin de)\s/i)

  return {
    rol: empiezaConRol && antes.trim() ? limpiar(antes) : null,
    accion: limpiar(inicioBeneficio === -1 ? resto : resto.slice(0, inicioBeneficio)),
    beneficio: inicioBeneficio === -1 ? null : resto.slice(inicioBeneficio).trim(),
  }
}

const PARTES: { clave: keyof Lectura; rotulo: string; marca: string; falta: string }[] = [
  { clave: 'rol', rotulo: 'Quién', marca: 'marca-1', falta: 'Falta quién: «Como…»' },
  { clave: 'accion', rotulo: 'Qué', marca: 'marca-2', falta: 'Falta qué: «quiero…»' },
  { clave: 'beneficio', rotulo: 'Para qué', marca: 'marca-3', falta: 'Falta el para qué: «para…»' },
]

/** La historia con marcatextos: quién, qué y para qué; lo que falta va punteado. */
const LecturaMarcada: React.FC<{ texto: string }> = ({ texto }) => {
  const lectura = leerHistoria(texto)
  return (
    <section className="border-t-tema border-linea pt-5">
      <h3 className="font-heading text-sm font-bold text-tinta">Así leí tu historia</h3>
      <p className="mt-2 text-[1.1875rem] leading-[1.95] text-tinta">
        {PARTES.map(({ clave, marca, falta }, i) => {
          const valor = lectura[clave]
          return (
            <React.Fragment key={clave}>
              {i > 0 && ' '}
              {valor ? (
                <span className={`marca ${marca}`}>{valor}</span>
              ) : (
                <span className="border-b-2 border-dashed border-terracota pb-px font-semibold text-terracota">
                  {falta}
                </span>
              )}
            </React.Fragment>
          )
        })}
      </p>
      <ul className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 text-sm text-tinta-suave">
        {PARTES.map(({ clave, rotulo, marca }) => (
          <li key={clave} className="inline-flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className={`${marca} inline-block h-[13px] w-[13px] rounded-[3px] border-tema border-transparent`}
            />
            {rotulo}
          </li>
        ))}
      </ul>
    </section>
  )
}

// ─── Piezas del resultado ───────────────────────────────────────────────────

/** Veredicto: banda, puntaje y una escala que muestra cuánto falta para aprobar. */
const Encabezado: React.FC<{ puntaje: number; segundaFrase: string }> = ({
  puntaje,
  segundaFrase,
}) => {
  const banda = BANDAS[bandaDePuntaje(puntaje)]
  const posicion = Math.min(100, Math.max(0, puntaje))
  return (
    <div className="animar-asentar">
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border-tema border-current px-3 py-1 font-heading text-[0.8125rem] font-bold ${banda.chip}`}
      >
        <banda.Icono aria-hidden="true" className="h-4 w-4" />
        {banda.nombre}
      </span>

      <p className="mb-1 mt-3.5 flex items-baseline gap-2.5">
        <b className="font-heading text-[4.2rem] font-extrabold leading-[0.95] tracking-[-0.03em] text-tinta">
          {puntaje.toFixed(0)}
        </b>
        <span className="text-[1.0625rem] text-tinta-suave">de 100 puntos</span>
      </p>

      <div aria-hidden="true">
        <div className="relative mb-2 mt-6 grid h-3 grid-cols-[60fr_20fr_20fr]">
          <span className="rounded-l-md border-tema border-transparent bg-zona-1 [.high-contrast_&]:border-white" />
          <span className="border-tema border-transparent bg-zona-2 [.high-contrast_&]:border-white" />
          <span className="rounded-r-md border-tema border-transparent bg-zona-3 [.high-contrast_&]:border-white" />
          <i
            className="absolute -top-1.5 h-6 w-1 -translate-x-0.5 rounded-sm bg-bosque shadow-[0_0_0_3px_var(--hoja)] transition-[left] duration-700 ease-[cubic-bezier(0.16,1,0.3,1)] motion-reduce:transition-none"
            style={{ left: `${posicion}%` }}
          />
        </div>
        <div className="grid grid-cols-[60fr_20fr_20fr] font-heading text-[0.8125rem] font-semibold text-tinta-suave">
          <span>Rechazada</span>
          <span>Revisión</span>
          <span>Aprobada</span>
        </div>
      </div>
      <p className="mt-1 text-[0.9375rem] text-tinta-suave">Se aprueba desde 80 puntos.</p>

      <p className="mt-2.5 font-heading text-[1.65rem] font-extrabold leading-[1.15] tracking-[-0.015em] text-tinta">
        {banda.veredicto}
      </p>
      <p className="mt-1.5 text-tinta-suave">{segundaFrase}</p>
    </div>
  )
}

const PuntajePorDimension: React.FC<{ puntajes: Record<string, number> }> = ({ puntajes }) => {
  const filas = Object.entries(puntajes).filter(([clave]) => clave in DIMENSIONES)
  if (filas.length === 0) return null
  return (
    <details className="group border-t-tema border-linea pt-3">
      <summary className="flex min-h-[44px] cursor-pointer list-none items-center justify-between gap-2 rounded-sm font-heading font-bold text-tinta">
        Puntaje por dimensión
        <ChevronDown
          aria-hidden="true"
          className="h-5 w-5 transition-transform duration-200 group-open:rotate-180"
        />
      </summary>
      <ul className="mt-2 space-y-3 pb-1">
        {filas.map(([clave, valor]) => (
          <li key={clave}>
            <div className="flex items-baseline justify-between gap-3 text-[0.9375rem]">
              <span className="text-tinta">{DIMENSIONES[clave]}</span>
              <b className="tabular-nums text-tinta">{Math.round(valor)}</b>
            </div>
            <div className="mt-1 h-2 overflow-hidden rounded-full bg-hueco">
              <div
                className="h-full rounded-full bg-enlace"
                style={{ width: `${Math.min(100, Math.max(2, valor))}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </details>
  )
}

const TITULO_SECCION = 'font-heading text-[1.2rem] font-extrabold text-tinta'
const NUMERO =
  'grid h-[34px] w-[34px] place-items-center rounded-full bg-limon font-heading text-base font-extrabold text-sobre-limon'

// ─── Panel de resultado ─────────────────────────────────────────────────────

interface Props {
  evaluating: boolean
  nlpResult: EvaluationResult | null
  aiResult: EvaluateStoryWithAIResponse | null
  storyText: string
  detalleAbierto: boolean
  onAlternarDetalle: () => void
  onApplySuggestion: (textoSugerido: string, tipo: string) => void
}

export const ResultadoEvaluacion: React.FC<Props> = ({
  evaluating,
  nlpResult,
  aiResult,
  storyText,
  detalleAbierto,
  onAlternarDetalle,
  onApplySuggestion,
}) => {
  if (evaluating) {
    return (
      <div role="status" className="space-y-3.5 py-4">
        <p className="font-heading text-[1.35rem] font-extrabold text-tinta">
          Leyendo tu historia…
        </p>
        <div className="h-1 overflow-hidden rounded-full bg-hueco">
          <div className="animar-leer h-full w-2/5 rounded-full bg-enlace" />
        </div>
        <p className="text-tinta-suave">
          Reviso la estructura, la claridad y los criterios de aceptación.
        </p>
      </div>
    )
  }

  if (!nlpResult && !aiResult) {
    return (
      <div className="space-y-3 py-4">
        <p className="font-heading text-[1.35rem] font-extrabold leading-snug text-tinta">
          Aquí verás qué tan lista está tu historia.
        </p>
        <p className="text-tinta-suave">
          Te diré el puntaje, cómo la leí y qué conviene mejorar primero. También puedes evaluar
          desde el editor con{' '}
          <kbd className="whitespace-nowrap rounded font-ui border-tema border-linea-fuerte bg-papel px-1.5 py-0.5 text-[0.85em] font-semibold text-tinta">
            Ctrl + Enter
          </kbd>
          .
        </p>
      </div>
    )
  }

  const botonDetalle = (
    <button
      type="button"
      onClick={onAlternarDetalle}
      aria-expanded={detalleAbierto}
      className="boton-secundario w-full"
    >
      {detalleAbierto ? 'Ocultar el detalle completo' : 'Ver el detalle completo'}
    </button>
  )

  // ── Solo IA: no hay hallazgos de reglas, el plan sale de sus recomendaciones
  if (!nlpResult && aiResult) {
    const recomendaciones = aiResult.recomendaciones?.slice(0, MAX_ACCIONES) ?? []
    return (
      <div className="space-y-5">
        <Encabezado
          puntaje={aiResult.score_global}
          segundaFrase={
            recomendaciones.length > 0
              ? 'Estas son las recomendaciones de la IA.'
              : 'La IA no dejó recomendaciones.'
          }
        />
        <LecturaMarcada texto={storyText} />
        {aiResult.analisis_cualitativo && (
          <p className="leading-relaxed text-tinta-suave">
            {aiResult.analisis_cualitativo}
          </p>
        )}
        {recomendaciones.length > 0 && (
          <section className="border-t-tema border-linea pt-5">
            <h3 className={TITULO_SECCION}>Qué mejorar primero</h3>
            <ol className="mt-1 divide-y divide-linea">
              {recomendaciones.map((recomendacion, i) => (
                <li key={i} className="grid grid-cols-[34px_1fr] gap-x-3.5 py-4">
                  <span className={NUMERO}>{i + 1}</span>
                  <p className="pt-1 leading-relaxed text-tinta">{recomendacion}</p>
                </li>
              ))}
            </ol>
          </section>
        )}
        <PuntajePorDimension puntajes={aiResult.scores_dimensiones} />
        <p className="text-[0.9375rem] text-tinta-suave">Evaluada con {aiResult.proveedor_usado}.</p>
        {botonDetalle}
      </div>
    )
  }

  if (!nlpResult) return null

  // ── Motor de reglas (solo o junto con la IA)
  const acciones = ordenarPorImpacto(nlpResult)
  const principales = acciones.slice(0, MAX_ACCIONES)
  const totalHallazgos = acciones.reduce((suma, a) => suma + a.veces, 0)
  const restantes = totalHallazgos - principales.reduce((suma, a) => suma + a.veces, 0)
  const reescrituras = (nlpResult.sugerencias_plantilla ?? []).slice(0, 2)

  const segundaFrase =
    principales.length === 0
      ? 'No encontré nada que corregir: tiene quién, qué y para qué.'
      : principales.length === 1
        ? 'Queda una sola cosa por revisar.'
        : `Empieza por la primera de estas ${principales.length} mejoras: es la que más sube el puntaje.`

  return (
    <div className="space-y-5">
      <Encabezado puntaje={nlpResult.score_global} segundaFrase={segundaFrase} />

      <LecturaMarcada texto={nlpResult.texto_original || storyText} />

      {principales.length > 0 && (
        <section className="border-t-tema border-linea pt-5">
          <h3 className={TITULO_SECCION}>Qué mejorar primero</h3>
          <ol className="mt-1 divide-y divide-linea">
            {principales.map(({ hallazgo, puntos, veces }, i) => (
              <li key={`${hallazgo.id_regla}-${i}`} className="grid grid-cols-[34px_1fr] gap-x-3.5 py-4">
                <span className={NUMERO}>{i + 1}</span>
                <div className="space-y-1.5">
                  <p className="font-heading text-[1.0625rem] font-bold leading-snug text-tinta">
                    {hallazgo.mensaje}
                  </p>
                  {hallazgo.valor_detectado && (
                    <p className="text-[0.9375rem] text-tinta-suave">
                      Lo encontré en: «{hallazgo.valor_detectado}»
                    </p>
                  )}
                  {veces > 1 && (
                    <p className="text-[0.9375rem] text-tinta-suave">
                      {veces === 2
                        ? 'Pasa lo mismo en otro lugar más.'
                        : `Pasa lo mismo en otros ${veces - 1} lugares.`}
                    </p>
                  )}
                  {hallazgo.sugerencia && (
                    <p className="leading-relaxed text-tinta-suave">{hallazgo.sugerencia}</p>
                  )}
                  <p className="inline-flex flex-wrap items-center gap-1.5 pt-0.5 font-heading text-[0.8125rem] font-bold text-enlace">
                    {puntos >= 0.5 && (
                      <>
                        <ArrowUp aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.6} />
                        Sube hasta {Math.round(puntos)}{' '}
                        {Math.round(puntos) === 1 ? 'punto' : 'puntos'} ·
                      </>
                    )}
                    <span>
                      {DIMENSIONES[hallazgo.dimension] ?? hallazgo.dimension} · {hallazgo.id_regla}
                    </span>
                  </p>
                </div>
              </li>
            ))}
          </ol>
          {restantes > 0 && (
            <p className="text-[0.9375rem] text-tinta-suave">
              {restantes === 1
                ? 'Hay 1 hallazgo más en el detalle completo.'
                : `Hay ${restantes} hallazgos más en el detalle completo.`}
            </p>
          )}
        </section>
      )}

      {reescrituras.length > 0 && (
        <section className="border-t-tema border-linea pt-5">
          <h3 className={TITULO_SECCION}>Una forma de escribirla</h3>
          <ul className="mt-3 space-y-3">
            {reescrituras.map((sugerencia) => {
              const esCriterio =
                sugerencia.tipo === 'BDD_CRITERIO' || sugerencia.accion === 'AGREGAR_CRITERIO'
              return (
                <li
                  key={sugerencia.id}
                  className="space-y-2.5 rounded-[10px] border-tema border-dashed border-enlace bg-papel px-4 py-3.5"
                >
                  <p className="font-heading text-sm font-bold text-tinta">{sugerencia.titulo}</p>
                  <p className={`leading-relaxed text-tinta ${esCriterio ? '' : 'text-[1.0625rem]'}`}>
                    {sugerencia.texto_sugerido}
                  </p>
                  <button
                    type="button"
                    onClick={() => onApplySuggestion(sugerencia.texto_sugerido, sugerencia.tipo)}
                    className="boton-secundario"
                  >
                    {esCriterio
                      ? 'Agregar este criterio'
                      : sugerencia.accion === 'DIVIDIR_HISTORIA'
                        ? 'Llevar al editor'
                        : 'Usar esta versión'}
                  </button>
                </li>
              )
            })}
          </ul>
        </section>
      )}

      {aiResult && (
        <p className="border-t-tema border-linea pt-4 text-[0.9375rem] leading-relaxed text-tinta-suave">
          La IA ({aiResult.proveedor_usado}) le dio{' '}
          <span className="tabular-nums text-tinta">{aiResult.score_global.toFixed(0)}</span>{' '}
          puntos y el motor de reglas,{' '}
          <span className="tabular-nums text-tinta">{nlpResult.score_global.toFixed(0)}</span>. El
          veredicto de arriba es el del motor de reglas.
        </p>
      )}

      <PuntajePorDimension
        puntajes={nlpResult.scores_dimensiones as unknown as Record<string, number>}
      />

      {botonDetalle}
    </div>
  )
}
