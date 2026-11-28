# Despliegue — Azure for Students + Neon

HU-CHECK UTS se publica sin tarjeta de crédito con tres servicios:

| Servicio | Para qué | Costo |
|---|---|---|
| **GitHub Actions** | Compila la imagen Docker y la publica en GitHub Container Registry (GHCR) | Gratis (repositorio público) |
| **Azure App Service** (Linux, plan B1) | Ejecuta la aplicación en una URL pública con HTTPS | Se descuenta del crédito de Azure for Students (unos US$0,45 por día) |
| **Neon** | Base de datos PostgreSQL permanente | Gratis (0,5 GB) |

La imagen (`Dockerfile` de la raíz) compila el frontend, instala el backend con los modelos de
spaCy y Sentence Transformers, aplica las migraciones al arrancar y sirve todo en el puerto 7860.
Cada push a `main` vuelve a compilarla (`.github/workflows/imagen.yml`).

> Hugging Face Spaces ya no ofrece Docker en el plan gratuito, y los planes gratis de 512 MB
> (por ejemplo, Render) no alcanzan: el backend usa unos 530 MB de RAM.

---

## 1. Neon (base de datos)

1. Entre a <https://neon.tech> y cree el proyecto `hu-check-uts`.
2. En **Connect**: branch `production`, base `neondb`, rol `neondb_owner` y **Connection pooling
   desactivado**.
3. Copie la cadena `postgresql://…?sslmode=require`. No la comparta ni la suba a un repositorio.

## 2. Imagen en GitHub

1. Cada push a `main` ejecuta el workflow **Imagen Docker** (pestaña **Actions**). La primera vez
   tarda unos 15 minutos.
2. Cuando termine, en el perfil de GitHub abra **Packages → test-uts-check → Package settings →
   Change visibility → Public**. Así Azure la descarga sin credenciales.

La imagen queda en `ghcr.io/camilo-pnz/test-uts-check:latest`.

## 3. Azure App Service

1. Entre a <https://portal.azure.com> con la cuenta de Azure for Students.
2. **Crear un recurso → Aplicación web** y complete:
   - **Suscripción:** Azure for Students
   - **Grupo de recursos:** nuevo, `hu-check-uts`
   - **Nombre:** `hu-check-uts` (define la URL `https://hu-check-uts.azurewebsites.net`; si está
     ocupado, agregue un sufijo)
   - **Publicar:** Contenedor
   - **Sistema operativo:** Linux
   - **Región:** una permitida por la suscripción (por ejemplo, *East US* o *Brazil South*)
   - **Plan de precios:** **Básico B1** (1,75 GB de RAM). No elija F1: no alcanza la memoria.
3. Pestaña **Contenedor**:
   - **Origen de la imagen:** Otros registros de contenedor
   - **Tipo de acceso:** Público
   - **URL del servidor del registro:** `https://ghcr.io`
   - **Imagen y etiqueta:** `camilo-pnz/test-uts-check:latest`
4. **Revisar y crear → Crear.**
5. En el recurso creado: **Configuración → Variables de entorno → Configuración de la aplicación**
   y agregue:

   | Nombre | Valor |
   |---|---|
   | `WEBSITES_PORT` | `7860` |
   | `DATABASE_URL` | La cadena de conexión de Neon |
   | `SECRET_KEY` | Una clave aleatoria de 64 caracteres (comando abajo) |
   | `DOCENTE_INVITE_CODE` | Un código inventado, solo para docentes |
   | `WEBSITES_CONTAINER_START_TIME_LIMIT` | `600` (el primer arranque carga los modelos) |

   Para generar `SECRET_KEY` en PowerShell:

   ```powershell
   -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 64 | ForEach-Object {[char]$_})
   ```

6. **Aplicar → Confirmar.** La app se reinicia sola.
7. En **Configuración → Configuración general**, active **Siempre activo** (*Always On*) para que no
   se duerma.
8. Revise el arranque en **Supervisión → Secuencia de registro** (*Log stream*). Cuando aparezca
   `Uvicorn running on http://0.0.0.0:7860`, abra `https://<nombre>.azurewebsites.net`.

## 4. Actualizar la aplicación

1. Suba los cambios a `main`; GitHub Actions publica la nueva imagen.
2. En Azure: **Información general → Reiniciar**. App Service descarga la imagen `latest`.

## 5. Al terminar

Para no gastar crédito, elimine el **grupo de recursos** `hu-check-uts` en el portal de Azure. La
base de datos de Neon se conserva aparte.

## Configuración que trae la imagen

| Variable | Valor | Motivo |
|---|---|---|
| `ENVIRONMENT` | `production` | Exige secretos reales y apaga el modo demo (sin cuentas de prueba) |
| `FRONTEND_DIR` | `/home/user/app/frontend_dist` | El backend sirve la interfaz compilada |
| `FRAME_ANCESTORS` | `'none'` | La app no se puede incrustar en otros sitios |
| `TRUSTED_PROXIES` | Redes privadas e internas | Lee la IP real del visitante detrás del proxy de Azure |
| `RATE_LIMIT_MAX_REQUESTS` | `600` | Un salón entero puede compartir la IP pública de la universidad |
| `LLM_PROVIDER` | `heuristic` | El asistente usa el respaldo sin conexión (sin claves de IA externas) |

En producción, si la base de datos no responde al arrancar, el contenedor se detiene con un error
en lugar de usar SQLite, que se perdería al reiniciar.

## Uso por estudiantes y docentes

- **Docentes primero:** se registran eligiendo el rol *Docente* e ingresando el
  `DOCENTE_INVITE_CODE`. Los proyectos creados antes de que haya docentes quedan sin docente y
  deben tomarse con **Tomar este proyecto**.
- **Estudiantes:** se registran con **Crear cuenta**.
- El comando oculto de cuentas de prueba (Ctrl + Alt + -) **no funciona** en este despliegue.
- El punto de la barra superior debe verse **verde**; si está rojo, revise `DATABASE_URL` y la
  secuencia de registro.
