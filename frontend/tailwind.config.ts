/** @type {import('tailwindcss').Config} */

// Las vistas anteriores usan las escalas de Tailwind (emerald, amber, rose…).
// Aquí se llevan a los tokens del tema para que respeten claro, oscuro y
// alto contraste: 50-100 son fondos; 200-400 y 700-900, texto y bordes.
const escala = (fondo: string, tono: string) => ({
  50: `var(--${fondo})`, 100: `var(--${fondo})`,
  200: `var(--${tono})`, 300: `var(--${tono})`, 400: `var(--${tono})`,
  700: `var(--${tono})`, 800: `var(--${tono})`, 900: `var(--${tono})`,
})
const verde = escala('oliva-fondo', 'oliva')
const ambar = escala('ocre-fondo', 'ocre')
const rojo = escala('arcilla-fondo', 'arcilla')
const frio = { ...escala('hueco', 'tinta'), 200: 'var(--linea-fuerte)' }
const neutro = {
  50: 'var(--hoja)', 100: 'var(--hueco)', 200: 'var(--linea)',
  300: 'var(--tinta-suave)', 400: 'var(--tinta-suave)', 500: 'var(--tinta-suave)',
  600: 'var(--tinta-suave)', 700: 'var(--tinta)', 800: 'var(--tinta)', 900: 'var(--tinta)',
}

export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        heading: ['Raleway', 'Trebuchet MS', 'sans-serif'],
        lectura: ['"Source Sans 3"', 'Segoe UI', 'system-ui', 'sans-serif'],
        ui: ['"Source Sans 3"', 'Segoe UI', 'system-ui', 'sans-serif'],
        codigo: ['"Source Sans 3"', 'Segoe UI', 'system-ui', 'sans-serif'],
        sans: ['"Source Sans 3"', 'Segoe UI', 'system-ui', 'sans-serif'],
      },
      colors: {
        blue: frio, indigo: frio, purple: frio, violet: frio, cyan: frio, sky: frio,
        fuchsia: rojo, pink: rojo, rose: rojo, red: rojo,
        amber: ambar, yellow: ambar, orange: ambar,
        emerald: verde, green: verde, teal: verde, lime: verde,
        slate: neutro, gray: neutro, zinc: neutro, neutral: neutro, stone: neutro,
        // Identidad UTS: tokens de tema (oscuro, claro y alto contraste)
        papel: 'var(--papel)',
        hoja: 'var(--hoja)',
        hueco: 'var(--hueco)',
        linea: { DEFAULT: 'var(--linea)', fuerte: 'var(--linea-fuerte)' },
        tinta: {
          DEFAULT: 'var(--tinta)',
          suave: 'var(--tinta-suave)',
          tenue: 'var(--tinta-tenue)',
        },
        bosque: { DEFAULT: 'var(--bosque)', hondo: 'var(--bosque-hondo)' },
        'sobre-bosque': {
          DEFAULT: 'var(--sobre-bosque)',
          suave: 'var(--sobre-bosque-suave)',
        },
        accion: { DEFAULT: 'var(--accion)', hover: 'var(--accion-hover)' },
        'sobre-accion': 'var(--sobre-accion)',
        terracota: { DEFAULT: 'var(--terracota)', fondo: 'var(--terracota-fondo)' },
        oliva: { DEFAULT: 'var(--oliva)', fondo: 'var(--oliva-fondo)' },
        ocre: { DEFAULT: 'var(--ocre)', fondo: 'var(--ocre-fondo)' },
        arcilla: { DEFAULT: 'var(--arcilla)', fondo: 'var(--arcilla-fondo)' },
        velo: 'var(--velo)',
        cabecera: 'var(--cabecera)',
        pie: 'var(--pie)',
        enlace: 'var(--enlace)',
        limon: 'var(--limon)',
        'sobre-limon': 'var(--sobre-limon)',
        zona: { 1: 'var(--zona-1)', 2: 'var(--zona-2)', 3: 'var(--zona-3)' },
        uts: {
          'verde-oscuro': 'var(--uts-verde-oscuro)',
          'verde-escudo': 'var(--uts-verde-escudo)',
          'verde-limon':  'var(--uts-verde-limon)',
          'papel':         'var(--uts-papel)',
          'blanco':        'var(--uts-blanco)',
          'arena':         'var(--uts-arena)',
          'beige':         'var(--uts-beige)',
          'morado':        '#A78BFA',
          'morado-claro':  '#3B185F',
          'magenta':       '#F87171',
          'magenta-claro': '#451A1A',
          'tinta':         'var(--uts-tinta)',
          'gris':          'var(--uts-gris)',
          'gris-suave':    'var(--uts-gris-suave)',
          'apagado':       'var(--uts-apagado)',
          'borde':         'var(--uts-borde)',
        },
        primary: {
          50: 'var(--hueco)', 100: 'var(--hueco)', 200: 'var(--linea-fuerte)',
          300: 'var(--enlace)', 400: 'var(--enlace)', 500: 'var(--enlace)', 600: 'var(--enlace)',
          700: 'var(--tinta)', 800: 'var(--tinta)', 900: 'var(--tinta)', 950: 'var(--tinta)',
        },
        accent: {
          DEFAULT: 'var(--accion)',
          hover:   'var(--accion-hover)',
          light:   'var(--enlace)',
        },
        surface: {
          DEFAULT: 'var(--uts-papel)',
          card:    'var(--uts-blanco)',
          warm:    'var(--uts-arena)',
          border:  'var(--uts-arena)',
        },
      },
      borderWidth: { tema: 'var(--grosor-borde)' },
      boxShadow: {
'uts-card': 'var(--sombra-tarjeta)',
        'uts-hover': 'var(--sombra-tarjeta)',
        'uts-glow': '0 0 0 2px var(--foco)',
      },
    },
  },
  plugins: [],
}
