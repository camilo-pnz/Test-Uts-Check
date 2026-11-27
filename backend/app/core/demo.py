"""
Catálogo de cuentas demo (4 docentes y 12 estudiantes).

Lo usan `seed_dev.py` (siembra con la clave de desarrollo) y `POST /auth/demo-login`, que solo
funciona con `settings.demo_activo` y solo con estos correos. Así el frontend no necesita
conocer ninguna contraseña.
"""

from __future__ import annotations

from typing import TypedDict

from app.models.user import UserRole


class CuentaDemo(TypedDict):
    email: str
    nombre: str
    rol: UserRole


DOCENTES_DEMO: list[CuentaDemo] = [
    {
        "email": "docente@correo.uts.edu.co",
        "nombre": "Prof. Carlos Mantilla (Principal)",
        "rol": UserRole.DOCENTE,
    },
    {
        "email": "docente.alvarez@correo.uts.edu.co",
        "nombre": "Prof. Martha Álvarez (Calidad Software)",
        "rol": UserRole.DOCENTE,
    },
    {
        "email": "docente.rodriguez@correo.uts.edu.co",
        "nombre": "Prof. Javier Rodríguez (Metodologías Ágiles)",
        "rol": UserRole.DOCENTE,
    },
    {
        "email": "docente.valencia@correo.uts.edu.co",
        "nombre": "Prof. Elena Valencia (Arquitectura Software)",
        "rol": UserRole.DOCENTE,
    },
]

ESTUDIANTES_DEMO: list[CuentaDemo] = [
    {"email": f"{correo}@correo.uts.edu.co", "nombre": nombre, "rol": UserRole.ESTUDIANTE}
    for correo, nombre in (
        ("estudiante", "Estudiante Demo Principal"),
        ("estudiante.andres", "Andrés Felipe Gómez"),
        ("estudiante.camila", "Camila Andrea Morales"),
        ("estudiante.diego", "Diego Fernando Castro"),
        ("estudiante.laura", "Laura Sofía Mendoza"),
        ("estudiante.mateo", "Mateo Alejandro Rueda"),
        ("estudiante.valentina", "Valentina Ortiz Ríos"),
        ("estudiante.sebastian", "Sebastián Camilo Silva"),
        ("estudiante.mariana", "Mariana Lucía Peña"),
        ("estudiante.julian", "Julián David Duarte"),
        ("estudiante.gabriela", "Gabriela María Torres"),
        ("estudiante.nicolas", "Nicolás Esteban Vargas"),
    )
]

CUENTAS_DEMO: dict[str, CuentaDemo] = {c["email"]: c for c in (*DOCENTES_DEMO, *ESTUDIANTES_DEMO)}
