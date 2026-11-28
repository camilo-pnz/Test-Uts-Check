from __future__ import annotations

import logging
import secrets
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("hucheck.config")

# Valores de ejemplo o por defecto que nunca deben usarse fuera de desarrollo
_PREFIJOS_CLAVE_INSEGURA = ("changeme", "cambia", "secret", "dev")
_CLAVES_BD_INSEGURAS = {"hucheck_pass", "postgres", "cambia_esta_contraseña", "password", ""}
LONGITUD_MINIMA_CLAVE = 32


class Settings(BaseSettings):
    """
    Configuración central de la aplicación.
    Lee variables de entorno (y del archivo .env si existe).
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── General ─────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    PROJECT_NAME: str = "HU-CHECK UTS"

    # ─── Base de datos ────────────────────────────────────────────────────────
    # Por defecto SQLite para ejecución local sin Docker; en producción / Docker se sobreescribe vía env
    DATABASE_URL: str = "sqlite:///./hucheck.db"

    # ─── Autenticación JWT ────────────────────────────────────────────────────
    SECRET_KEY: str = "changeme_in_production_use_a_long_random_string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ─── Registro y modo demo ────────────────────────────────────────────────
    # El registro público solo crea estudiantes. Un docente se registra con este código
    # (si no se define, nadie puede registrarse como docente por la API).
    DOCENTE_INVITE_CODE: str | None = None
    # Cuentas demo de 1 clic (/auth/demo-login). None => activo salvo en producción.
    DEMO_MODE: bool | None = None

    @property
    def demo_activo(self) -> bool:
        if self.DEMO_MODE is not None:
            return self.DEMO_MODE
        return self.ENVIRONMENT.strip().lower() != "production"

    # ─── CORS ─────────────────────────────────────────────────────────────────
    # En producción, reemplazar con los dominios reales separados por coma
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost",
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # ─── IA Generativa Opcional (Sprint 7) ────────────────────────────────────
    LLM_PROVIDER: str = "auto"  # "ollama" | "gemini" | "heuristic" | "auto"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3:latest"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-flash-lite-latest"
    LLM_TIMEOUT_SECONDS: float = 12.0

    # ─── Seguridad & OWASP (Sprint 7) ─────────────────────────────────────────
    RATE_LIMIT_ENABLED: bool = True
    # Proxies cuya cabecera X-Forwarded-For se acepta (IPs o CIDR). Vacío = ninguno: la IP
    # del cliente es la de la conexión. En Docker se fija la IP del contenedor de nginx.
    TRUSTED_PROXIES: list[str] = []
    # Despliegue de un solo contenedor (Hugging Face): carpeta del build del frontend que sirve
    # el propio backend, y quién puede incrustar la app en un iframe (CSP frame-ancestors).
    FRONTEND_DIR: str | None = None
    # Enlace público del formulario de opinión (Microsoft Forms, Google Forms…). Si está vacío,
    # la interfaz no muestra el botón «Danos tu opinión».
    FEEDBACK_FORM_URL: str | None = None
    FRAME_ANCESTORS: str = "'none'"
    RATE_LIMIT_MAX_REQUESTS: int = 120  # requests por minuto por IP
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    # Intentos fallidos de inicio de sesión antes de bloquear temporalmente (por ventana)
    LOGIN_MAX_FALLOS_POR_ORIGEN: int = 5  # misma cuenta desde la misma IP
    LOGIN_MAX_FALLOS_POR_CUENTA: int = 20  # misma cuenta desde cualquier IP (ataque distribuido)
    LOGIN_VENTANA_MINUTOS: int = 15
    # Llamadas al asistente IA por usuario y minuto (cada una puede consumir cuota del LLM)
    ASSISTANT_MAX_REQUESTS_PER_MINUTE: int = 10
    MAX_INPUT_TEXT_LENGTH: int = 4000
    # Tamaño máximo del cuerpo de una petición (413 si se supera)
    MAX_BODY_BYTES: int = 256 * 1024
    # Tope de trabajo del blindaje por petición: corre ANTES de validar el esquema, así que
    # necesita su propio límite (una HU de 4000 + 30 criterios de 2000 caben con holgura)
    GUARD_MAX_CADENAS: int = 300
    GUARD_MAX_CARACTERES: int = 80_000
    ENABLE_SECURITY_HEADERS: bool = True

    # ─── Blindaje de entradas: pausa por reincidencia ────────────────────────
    GUARD_PAUSE_ENABLED: bool = True
    GUARD_MAX_BLOCKS: int = 5  # bloqueos tolerados dentro de la ventana
    GUARD_WINDOW_MINUTES: int = 15

    # ─── Validación de la configuración ──────────────────────────────────────
    @property
    def es_produccion(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    def problemas_de_seguridad(self) -> list[str]:
        """Configuraciones inseguras detectadas (vacía si todo está bien)."""
        problemas: list[str] = []
        clave = self.SECRET_KEY.strip()
        if len(clave) < LONGITUD_MINIMA_CLAVE or clave.lower().startswith(_PREFIJOS_CLAVE_INSEGURA):
            problemas.append(
                f"SECRET_KEY es un valor de ejemplo o tiene menos de {LONGITUD_MINIMA_CLAVE} "
                "caracteres: cualquiera podría firmar tokens JWT válidos."
            )
        if not self.DATABASE_URL.startswith("sqlite"):
            clave_bd = urlsplit(self.DATABASE_URL).password or ""
            if clave_bd in _CLAVES_BD_INSEGURAS:
                problemas.append("La contraseña de la base de datos es un valor por defecto.")
        if self.es_produccion and self.demo_activo:
            problemas.append("DEMO_MODE está activo en producción (cuentas de 1 clic).")
        return problemas


def validar_configuracion(config: Settings) -> None:
    """
    En producción, una configuración insegura impide arrancar. En desarrollo solo avisa; si la
    clave JWT está vacía usa una aleatoria efímera (las sesiones caducan al reiniciar).
    """
    problemas = config.problemas_de_seguridad()
    if config.es_produccion and problemas:
        lista = "".join(f"\n- {p}" for p in problemas)
        raise RuntimeError(
            f"Configuración insegura para producción:{lista}\n"
            "Define los valores reales en el entorno o en .env (ver backend/.env.example)."
        )
    if not config.SECRET_KEY.strip():
        config.SECRET_KEY = secrets.token_urlsafe(48)
        logger.warning("SECRET_KEY vacía: se usa una clave aleatoria efímera (solo desarrollo).")
    for problema in problemas:
        logger.warning("Configuración insegura (aceptada solo en desarrollo): %s", problema)


settings = Settings()
validar_configuracion(settings)
