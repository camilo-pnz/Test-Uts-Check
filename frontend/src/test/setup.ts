// Configuración global de tests con testing-library.
// La entrada «/vitest» registra los matchers (toBeInTheDocument, ...) en el `expect` de Vitest
// y sus tipos; la entrada genérica dejó de tiparse con Vitest 5.
import '@testing-library/jest-dom/vitest'
