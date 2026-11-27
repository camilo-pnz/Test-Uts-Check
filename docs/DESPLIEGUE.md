# Despliegue gratuito — Hugging Face Spaces + Neon

HU-CHECK UTS se publica en internet sin costo con dos servicios:

| Servicio | Para qué | Plan |
|---|---|---|
| **Hugging Face Spaces** (Docker) | Ejecuta la aplicación (interfaz + API + motor NLP) en una URL pública con HTTPS | Gratis: 2 vCPU y 16 GB de RAM |
| **Neon** | Base de datos PostgreSQL permanente | Gratis: 0,5 GB |

La imagen es un solo contenedor (`Dockerfile` de la raíz del repositorio): compila el frontend,
instala el backend con los modelos de spaCy y Sentence Transformers, aplica las migraciones al
arrancar y sirve todo en el puerto 7860. El repositorio del Space solo tiene ese `Dockerfile` y
un `README.md`; el código se descarga del repositorio público
`https://github.com/camilo-pnz/Test-Uts-Check` en cada compilación.

---

## 1. Neon (base de datos)

1. Entre a <https://neon.tech> y cree una cuenta (puede usar Google o GitHub).
2. Cree un proyecto llamado `hu-check-uts`, en la región más cercana (por ejemplo, *AWS US East*).
3. En **Connection string**, copie la cadena de conexión. Tiene esta forma:
   `postgresql://usuario:clave@ep-xxxx.us-east-2.aws.neon.tech/neondb?sslmode=require`
4. Guárdela en un lugar seguro: se pega solo en Hugging Face (paso 2.3). No la comparta ni la
   suba a ningún repositorio.

## 2. Hugging Face (aplicación)

1. Entre a <https://huggingface.co> y cree una cuenta.
2. Cree el Space: **New → Space**
   - **Space name:** `hu-check-uts`
   - **SDK:** Docker → *Blank*
   - **Hardware:** CPU basic (free)
   - **Visibility:** Public (los estudiantes entran sin cuenta)
3. En el Space, abra **Settings → Variables and secrets → New secret** y cree:

   | Nombre | Valor |
   |---|---|
   | `DATABASE_URL` | La cadena de conexión de Neon |
   | `SECRET_KEY` | Una clave aleatoria de 64 caracteres (ver el comando abajo) |
   | `DOCENTE_INVITE_CODE` | Un código inventado; los docentes lo usan para registrarse |

   Para generar `SECRET_KEY` en Windows (PowerShell):

   ```powershell
   -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 64 | ForEach-Object {[char]$_})
   ```

4. Cree un token de acceso: **Settings (de su perfil) → Access Tokens → New token**, tipo
   **Write**. Se usa una sola vez para subir los archivos del Space.

## 3. Subir los archivos del Space

Desde la raíz del repositorio, en PowerShell (reemplace `SU_USUARIO`):

```powershell
git clone https://huggingface.co/spaces/SU_USUARIO/hu-check-uts $env:TEMP\hu-check-space
```

```powershell
Copy-Item Dockerfile, deploy\huggingface\README.md $env:TEMP\hu-check-space -Force
```

```powershell
cd $env:TEMP\hu-check-space; git add Dockerfile README.md; git commit -m "Despliegue de HU-CHECK UTS"; git push
```

Al hacer `git push`, Git pide usuario y contraseña: el usuario es su nombre de Hugging Face y la
contraseña es el **token** del paso 2.4.

La primera compilación tarda entre 10 y 20 minutos (descarga PyTorch y los modelos). El progreso
se ve en la pestaña **Logs** del Space. Al terminar, la aplicación queda en:

`https://SU_USUARIO-hu-check-uts.hf.space`

## 4. Mantenerlo activo

Un Space gratuito se suspende tras **48 horas sin visitas** y se reactiva con la siguiente visita
(tarda uno o dos minutos). Para evitarlo:

1. Cree una cuenta en <https://cron-job.org>.
2. Programe un trabajo cada 6 horas a `https://SU_USUARIO-hu-check-uts.hf.space/api/health`.

## 5. Actualizar la aplicación

1. Suba los cambios al repositorio público `Test-Uts-Check` (rama `main`).
2. En el Space: **Settings → Factory rebuild**. La imagen vuelve a descargar el código.

## Configuración que trae la imagen

| Variable | Valor | Motivo |
|---|---|---|
| `ENVIRONMENT` | `production` | Exige secretos reales y apaga el modo demo (sin cuentas de prueba) |
| `FRONTEND_DIR` | `/home/user/app/frontend_dist` | El backend sirve la interfaz compilada |
| `FRAME_ANCESTORS` | `https://huggingface.co` | Permite ver la app dentro de la página del Space |
| `TRUSTED_PROXIES` | Redes privadas | Lee la IP real del visitante detrás del proxy de Hugging Face |
| `RATE_LIMIT_MAX_REQUESTS` | `600` | Un salón entero puede compartir la IP pública de la universidad |
| `LLM_PROVIDER` | `heuristic` | El asistente usa el respaldo sin conexión (sin claves de IA externas) |

En producción, si la base de datos no responde al arrancar, el contenedor se detiene con un error
en lugar de usar SQLite: el disco del Space se borra al reiniciar y se perderían datos.

## Uso por estudiantes y docentes

- **Estudiantes:** se registran con **Crear cuenta** (quedan como estudiantes).
- **Docentes:** se registran eligiendo el rol *Docente* e ingresando el `DOCENTE_INVITE_CODE`.
- El comando oculto de cuentas de prueba (Ctrl + Alt + -) **no funciona** en este despliegue,
  porque el modo demo está apagado en producción.
- El punto de la barra superior debe verse **verde**; si está rojo, revise `DATABASE_URL` y los
  registros (**Logs**) del Space.
