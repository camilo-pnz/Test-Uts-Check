"""
conftest.py — Configuración global de pytest para aislar la base de datos de pruebas.
Garantiza que ejecutar pytest NUNCA modifique ni contamine la base de datos PostgreSQL de desarrollo.
"""

from __future__ import annotations

import os

# Forzar base de datos SQLite aislada para pruebas antes de importar la aplicación
os.environ["DATABASE_URL"] = "sqlite:///./test_suite.db"
# La pausa por reincidencia se prueba de forma explícita (test_security_blocks.py)
os.environ["GUARD_PAUSE_ENABLED"] = "false"
# El rate limit global es en memoria y por IP: con toda la suite desde la misma IP se agota
# según cuántas pruebas haya. Se prueba de forma explícita en test_regresion_ataques.py (S8).
os.environ["RATE_LIMIT_ENABLED"] = "false"
