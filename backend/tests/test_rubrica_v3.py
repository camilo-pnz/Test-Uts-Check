"""
Pruebas de la rúbrica v3 (2.0.0), recalibrada con el 80 % del dataset v2.

Cubren: la puntuación por topes, las reglas nuevas del catálogo 23-62, las «trampas»
(casos válidos que parecen error), que las rúbricas anteriores sigan funcionando igual y
que la exactitud frente al Gold Standard no retroceda.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from app.nlp.evaluator import (
    _load_nlp,
    _puntuar_por_topes,
    cargar_rubrica,
    evaluar_con,
    evaluate,
    get_rubrica,
)
from app.nlp.rules import HURuleSet

BACKEND = Path(__file__).resolve().parents[1]
DATASET_V2 = BACKEND.parent / "DataSet" / "dataset_completo_300_hu_v2.json"
DATASET_V1 = BACKEND.parent / "DataSet" / "prompts_Dataset_v1" / "dataset_completo_300_hu.json"

CA_BUENO = [
    "Escenario 1: Registro exitoso\n"
    "Dado que la cuenta 0123-4567 no está inscrita\n"
    "Cuando la inscribo con la cédula 1.098.765.432\n"
    'Entonces la cuenta aparece en mi lista con el estado "Activa"\n\n'
    "Escenario 2: Cuenta repetida\n"
    "Dado que la cuenta 0123-4567 ya está inscrita\n"
    "Cuando intento inscribirla de nuevo\n"
    'Entonces el sistema la rechaza con el mensaje "La cuenta ya está inscrita"'
]


def _ids(resultado: dict) -> set[str]:
    return {h["id_regla"] for h in resultado["hallazgos"]}


def _evaluar(hu: str, ca: list[str] | None = None) -> dict:
    return evaluate(hu, CA_BUENO if ca is None else ca)


# ─── Rúbrica y puntuación por topes ──────────────────────────────────────────


def test_rubrica_activa_es_la_v3() -> None:
    r = get_rubrica()
    assert r["version"] == "2.0.0"
    assert r["agregacion"] == "topes"
    assert sum(d["peso"] for d in r["dimensiones"].values()) == pytest.approx(1.0)


def test_cada_regla_solo_topa_criterios_de_su_dimension() -> None:
    for dim, info in get_rubrica()["dimensiones"].items():
        for regla in info["reglas"]:
            assert set(regla["topes"]) <= set(info["criterios"]), (dim, regla["id"])
            assert all(0 <= v <= 2 for v in regla["topes"].values()), regla["id"]


def test_topes_no_se_acumulan_sobre_el_mismo_criterio() -> None:
    rubrica = {
        "dimensiones": {
            "demo": {
                "criterios": ["C", "T"],
                "reglas": [
                    {"id": "R1", "topes": {"C": 1}},
                    {"id": "R2", "topes": {"C": 1}},
                    {"id": "R3", "topes": {"T": 0}},
                ],
            }
        }
    }
    h = [{"id_regla": r, "dimension": "demo"} for r in ("R1", "R2")]
    scores, niveles = _puntuar_por_topes(rubrica, h)
    assert niveles["demo"] == {"C": 1.0, "T": 2.0}
    assert scores["demo"] == 75.0  # dos reglas sobre C descuentan una sola vez
    h.append({"id_regla": "R3", "dimension": "demo"})
    assert _puntuar_por_topes(rubrica, h)[0]["demo"] == 25.0


def test_hu_correcta_obtiene_100() -> None:
    r = _evaluar(
        "Como titular de cuenta de ahorros quiero inscribir la cuenta de un tercero con su "
        "número de cuenta y tipo de documento para transferirle sin volver a digitar sus datos"
    )
    assert r["score_global"] == 100.0, r["hallazgos"]


def test_escala_y_bandas_se_mantienen() -> None:
    r = _evaluar("Como usuario quiero lo de los pagos que sea fácil y rápido", ca=[])
    assert 0 <= r["score_global"] <= 100
    assert r["banda"] == "Rechazada"
    assert all(0 <= v <= 100 for v in r["scores_dimensiones"].values())


# ─── Reglas nuevas ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("hu", "regla"),
    [
        (
            "Como director de oficina quiero abrir la caja sin que no se pueda abrir a menos "
            "que no tenga tope asignado para controlar el efectivo",
            "C003",
        ),
        (
            "Como jefe de bodega quiero manejar la mercancía en cuarentena para que no se "
            "despache producto sin liberar",
            "C010",
        ),
        (
            "Como titular de tarjeta quiero ver mi tarjeta virtual en un modal centrado con "
            "el botón abajo a la derecha para no exponer mis datos",
            "C012",
        ),
        (
            "Como analista quiero cruzar el reporte contra el balance para evitar errores. "
            "Debe quedar listo para el cierre de diciembre",
            "C013",
        ),
        (
            "Como paciente quiero pedir la toma de muestras desde que solicito el servicio "
            "hasta que me llegan los resultados para no desplazarme",
            "A006",
        ),
        (
            "Como médico o enfermera de hospitalización quiero registrar los signos vitales "
            "para dejar constancia del turno",
            "A007",
        ),
        (
            "Como cliente quiero recargar el celular desde mi cuenta para no ir a la tienda "
            "y también para acumular puntos",
            "A008",
        ),
        (
            "Como estudiante quiero inscribirme en la ruta del bus y además ver en el mapa "
            "dónde va el bus para no perder el transporte",
            "A001",
        ),
        ("Como coordinadora de egresados quiero el sistema de seguimiento a egresados", "A005"),
        (
            "Como docente quiero reportar un pupitre dañado usando el módulo de inventario "
            "que todavía está en desarrollo para que lo reparen",
            "EST004",
        ),
        (
            "Como analista quiero importar todos los registros de todas las fincas de todos "
            "los años para compararlos",
            "EST008",
        ),
        (
            "Como gerente quiero que una inteligencia artificial detecte facturas adulteradas "
            "para reducir el fraude",
            "EST009",
        ),
        (
            "Como estudiante quiero el campo de contacto de emergencia en el formulario para "
            "que me ubiquen",
            "E011",
        ),
        (
            "Como auxiliar quiero registrar los signos vitales para que el equipo de "
            "desarrollo pueda probar el sistema",
            "E012",
        ),
    ],
)
def test_regla_nueva_se_dispara(hu: str, regla: str) -> None:
    assert regla in _ids(_evaluar(hu))


def test_lista_comprobable_no_se_trata_como_sin_formato() -> None:
    lista = ["- Con saldo de $3.000.000 y tasa de 0,1 %: el día 1 se abonan $3.000."]
    tareas = ["- Crear el trigger trg_llave_unica\n- Crear el componente TablaComisiones"]
    hu = "Como ahorrador quiero ver los intereses abonados cada día para controlar mi saldo"
    con_lista, con_tareas = _evaluar(hu, lista), _evaluar(hu, tareas)
    assert "CA011" in _ids(con_lista)
    assert "CA002" not in _ids(con_lista)
    assert "CA002" in _ids(con_tareas)
    assert (
        con_lista["scores_dimensiones"]["criterios_ac"]
        > (con_tareas["scores_dimensiones"]["criterios_ac"])
    )


def test_resultado_no_observable_en_criterio() -> None:
    ca = ["Dado que cierro el turno\nCuando guardo los pendientes\nEntonces todo queda bien"]
    r = _evaluar("Como cajero quiero cerrar mi turno para entregar la caja al siguiente", ca)
    assert "CA004" in _ids(r)


# ─── Trampas: casos válidos que no deben castigarse ──────────────────────────


@pytest.mark.parametrize(
    ("hu", "regla_que_no_aplica"),
    [
        (
            "Como cliente con microcrédito vigente quiero ver el estado de mi reclamación "
            "para no llamar a la aseguradora",
            "E005",
        ),
        (
            "Como programadora de quirófanos quiero asignar una cirugía a un quirófano para "
            "aprovechar las salas",
            "E006",
        ),
        (
            "Como cirujano general kiero consultar en que va cada muestra que mande a "
            "patologia para saber cuando llamar al paciente",
            "E002",
        ),
        (
            "Como viverista quiero registrar cuantas chapolas salen de cada cama porque así "
            "sé cuantas plantas tendré",
            "E003",
        ),
        (
            "Como titular de tarjeta quiero ver mi cashback del mes con la consulta cargando "
            "rápido, en menos de 2 segundos, para decidir mis compras",
            "C001",
        ),
        (
            "Como coordinadora de cartera quiero exportar a Excel las facturas vencidas para "
            "priorizar los cobros",
            "C004",
        ),
        (
            "Como enfermera quiero registrar cada dosis con el biológico, el lote y la fecha "
            "para tener la trazabilidad",
            "A001",
        ),
        (
            "Como enfermera quiero registrar cada dosis con el biológico, el lote y la fecha "
            "para tener la trazabilidad",
            "A005",
        ),
    ],
)
def test_trampa_no_se_castiga(hu: str, regla_que_no_aplica: str) -> None:
    assert regla_que_no_aplica not in _ids(_evaluar(hu))


# ─── Las rúbricas anteriores no cambian ──────────────────────────────────────


def test_rubrica_anterior_sigue_disponible_y_sin_reglas_v3() -> None:
    rubrica = cargar_rubrica("rubrica_v2.yml")
    assert rubrica["version"] == "1.3.0"
    ruleset = HURuleSet(_load_nlp(), rubrica)
    r = evaluar_con(
        "Como estudiante, quiero subir mis tareas en formato PDF "
        "para que el profesor las revise antes de la fecha límite.",
        None,
        rubrica,
        ruleset,
    )
    # Valores del motor 1.3.0 antes de la recalibración.
    assert r["rubrica_version"] == "1.3.0"
    assert r["scores_dimensiones"] == {
        "estructura": 100.0,
        "claridad": 100.0,
        "atomicidad": 100.0,
        "estimabilidad": 65.0,
        "criterios_ac": 0.0,
    }
    assert r["score_global"] == 67.1
    assert "reglas_disparadas" not in r["analisis_raw"]


# ─── Exactitud frente al Gold Standard ───────────────────────────────────────


def _calibrador():  # noqa: ANN202
    spec = importlib.util.spec_from_file_location(
        "calibrar_rubrica", BACKEND / "scripts" / "calibrar_rubrica.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_particion_80_20_es_determinista_y_estratificada() -> None:
    if not DATASET_V2.exists():
        pytest.skip("Dataset v2 no disponible en este entorno")
    cal = _calibrador()
    data = json.loads(DATASET_V2.read_text(encoding="utf-8"))
    train, test = cal.particion_v2(data)
    assert (len(train), len(test)) == (240, 60)
    assert not train & test
    assert cal.particion_v2(data) == (train, test)
    por_dominio = {d["dominio"] for d in data}
    for dominio in por_dominio:
        assert sum(d["dominio"] == dominio and str(d["id"]) in test for d in data) == 10


def test_exactitud_no_retrocede() -> None:
    """Topes holgados sobre lo medido al recalibrar (prueba 7,60; entrenamiento 6,40).

    v1 lleva la etiqueta C de etiquetas_C_v1.json (v3 mide 4,75 con ella; 5,87 sin ella).
    """
    if not (DATASET_V2.exists() and DATASET_V1.exists()):
        pytest.skip("Datasets no disponibles en este entorno")
    cal = _calibrador()
    cj = cal.conjuntos()
    limites = {"test_v2": (9.5, 0.84), "train_v2": (7.5, 0.85), "v1": (7.0, 0.87)}
    for nombre, (mae_max, r_min) in limites.items():
        m = cal.metricas(cal.evaluar_dataset(cj[nombre], "rubrica_v3.yml"))
        assert m["mae"] <= mae_max, (nombre, m["mae"])
        assert m["pearson_r"] >= r_min, (nombre, m["pearson_r"])


# ─── Rúbrica v4 (candidata, no activa) ───────────────────────────────────────


@pytest.mark.parametrize(
    ("hu", "regla"),
    [
        (
            "Como sistema de biblioteca quiero indexar los libros nuevos para que los lectores "
            "los encuentren el mismo día.",
            "E006",
        ),
        (
            "Como enfermero jefe quiero registrar la nota de entrega de turno de cada paciente "
            "para que el sistema funcione correctamente.",
            "E007",
        ),
        (
            "Como médico de urgencias quiero consultar la afiliación del paciente para usar el sistema.",
            "E007",
        ),
    ],
)
def test_senales_v4_solo_en_la_v4(hu: str, regla: str) -> None:
    nlp = _load_nlp()
    v3, v4 = cargar_rubrica("rubrica_v3.yml"), cargar_rubrica("rubrica_v4.yml")
    assert regla in _ids(evaluar_con(hu, CA_BUENO, v4, HURuleSet(nlp, v4)))
    assert regla not in _ids(evaluar_con(hu, CA_BUENO, v3, HURuleSet(nlp, v3)))


def test_v4_no_marca_rol_de_negocio_con_sistema() -> None:
    v4 = cargar_rubrica("rubrica_v4.yml")
    hu = (
        "Como administrador del sistema quiero bloquear las cuentas inactivas por más de 90 días "
        "para proteger los datos de los pacientes."
    )
    assert "E006" not in _ids(evaluar_con(hu, CA_BUENO, v4, HURuleSet(_load_nlp(), v4)))


def test_particion_v1_y_etiqueta_c() -> None:
    if not DATASET_V1.exists():
        pytest.skip("Dataset v1 no disponible en este entorno")
    cal = _calibrador()
    v1 = cal.cargar_v1()
    assert all(it["C"] in (0, 1, 2) for it in v1)
    train, test = cal.particion_v1(v1)
    assert (len(train), len(test)) == (240, 60)
    assert not train & test
    assert cal.particion_v1(v1) == (train, test)
