"""
IP real del cliente detrás de proxies.

`X-Forwarded-For` lo puede escribir cualquiera. Solo se tiene en cuenta si la conexión viene
de un proxy de confianza (`TRUSTED_PROXIES`, IPs o redes CIDR). En ese caso se recorre la
cabecera de derecha a izquierda y se toma la primera IP que no sea de un proxy de confianza:
lo que un cliente añada por la izquierda no puede suplantar su IP.
"""

from __future__ import annotations

import ipaddress
from functools import lru_cache

from starlette.requests import Request

from app.core.config import settings

Red = ipaddress.IPv4Network | ipaddress.IPv6Network


@lru_cache(maxsize=8)
def _redes(proxies: tuple[str, ...]) -> tuple[Red, ...]:
    redes: list[Red] = []
    for valor in proxies:
        try:
            redes.append(ipaddress.ip_network(valor.strip(), strict=False))
        except ValueError:
            continue
    return tuple(redes)


def _es_de_confianza(ip: str, redes: tuple[Red, ...]) -> bool:
    try:
        direccion = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(direccion in red for red in redes)


def es_https(request: Request) -> bool:
    """HTTPS directo o informado por un proxy de confianza (X-Forwarded-Proto)."""
    if request.url.scheme == "https":
        return True
    par = request.client.host if request.client else ""
    redes = _redes(tuple(settings.TRUSTED_PROXIES))
    proto = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
    return proto == "https" and _es_de_confianza(par, redes)


def ip_cliente(request: Request) -> str:
    """IP del cliente para rate limit, pausa del blindaje y registro de bloqueos."""
    par = request.client.host if request.client else "desconocida"
    redes = _redes(tuple(settings.TRUSTED_PROXIES))
    if not redes or not _es_de_confianza(par, redes):
        return par[:64]
    saltos = [s.strip() for s in request.headers.get("X-Forwarded-For", "").split(",")]
    saltos = [s for s in saltos if s]
    for ip in reversed(saltos):
        if not _es_de_confianza(ip, redes):
            return ip[:64]
    return (saltos[0] if saltos else par)[:64]
