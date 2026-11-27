"""
Freno a la fuerza bruta en el inicio de sesión (OWASP A07:2021).

Cuenta los intentos FALLIDOS por cuenta y origen (correo + IP) y por cuenta (cualquier IP).
Superado el límite dentro de la ventana, el login responde 429 hasta que caduquen los fallos.
El límite por origen frena a un atacante; el límite por cuenta, más alto, frena un ataque
distribuido sin permitir que una sola IP bloquee la cuenta de otra persona con 5 intentos.

Como el rate limit global, vive en memoria del proceso (ver PENDIENTES_SEGURIDAD.txt).
"""

from __future__ import annotations

import time
from collections import defaultdict

from app.core.config import settings

_fallos: dict[str, list[float]] = defaultdict(list)


def _vigentes(clave: str, ahora: float) -> list[float]:
    ventana = settings.LOGIN_VENTANA_MINUTOS * 60
    vigentes = [t for t in _fallos[clave] if t > ahora - ventana]
    if vigentes:
        _fallos[clave] = vigentes
    else:
        _fallos.pop(clave, None)
    return vigentes


def _claves(correo: str, ip: str) -> tuple[str, str]:
    cuenta = correo.strip().lower()
    return f"cuenta:{cuenta}", f"origen:{cuenta}|{ip}"


def segundos_de_bloqueo(correo: str, ip: str) -> int:
    """Segundos que faltan para poder intentar de nuevo; 0 si no está bloqueado."""
    ahora = time.time()
    ventana = settings.LOGIN_VENTANA_MINUTOS * 60
    por_cuenta, por_origen = _claves(correo, ip)
    espera = 0.0
    for clave, maximo in (
        (por_origen, settings.LOGIN_MAX_FALLOS_POR_ORIGEN),
        (por_cuenta, settings.LOGIN_MAX_FALLOS_POR_CUENTA),
    ):
        vigentes = _vigentes(clave, ahora)
        if len(vigentes) >= maximo:
            espera = max(espera, vigentes[-maximo] + ventana - ahora)
    return int(espera) + 1 if espera > 0 else 0


def registrar_fallo(correo: str, ip: str) -> None:
    ahora = time.time()
    for clave in _claves(correo, ip):
        _fallos[clave].append(ahora)


def limpiar(correo: str, ip: str) -> None:
    """Un inicio de sesión correcto borra los fallos de ese origen."""
    _fallos.pop(_claves(correo, ip)[1], None)
