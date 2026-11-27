"""
Calibración de la rúbrica v4 con los datasets v1 y v2 (600 HU).

Uso (desde backend/, con el .venv activado):
  python scripts/calibrar_rubrica.py medir --conjunto train     # métricas del motor
  python scripts/calibrar_rubrica.py diagnosticar claridad      # peores HU de entrenamiento
  python scripts/calibrar_rubrica.py ajustar --aplicar          # ajusta topes y pesos (80 %)
  python scripts/calibrar_rubrica.py validar                    # estabilidad (5 particiones)
  python scripts/calibrar_rubrica.py comparar                   # rúbrica v3 vs v4

Reglas del procedimiento:
  - Cada dataset se parte 80/20 con semilla fija: v2 por dominio y foco_lote (la misma
    partición con la que se calibró la v3), v1 por dominio y banda humana. Solo los dos
    80 % (480 HU) se usan para ajustar; los dos 20 % (60 + 60 HU) solo para validar.
  - v1 se generó sin el criterio C: su etiqueta sale de
    DataSet/prompts_Dataset_v1/etiquetas_C_v1.json y no se modifica el dataset original.
  - No se modifica ningún dataset ni resultado previo: todo se escribe en
    DataSet/resultados/ con sufijo _v4.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.nlp.evaluator import _load_nlp, cargar_rubrica, evaluar_con  # noqa: E402
from app.nlp.rules import HURuleSet  # noqa: E402

RAIZ = BACKEND.parent
V1 = RAIZ / "DataSet" / "prompts_Dataset_v1" / "dataset_completo_300_hu.json"
V1_C = RAIZ / "DataSet" / "prompts_Dataset_v1" / "etiquetas_C_v1.json"
V2 = RAIZ / "DataSet" / "dataset_completo_300_hu_v2.json"
RESULTADOS = RAIZ / "DataSet" / "resultados"
RUBRICAS = BACKEND / "app" / "nlp" / "rubrica"
RUBRICA_ANTERIOR = "rubrica_v3.yml"
RUBRICA_NUEVA = "rubrica_v4.yml"
SUFIJO = "v4"
# Topes y pesos de catálogo (antes de cualquier ajuste), guardados al calibrar la v3.
AJUSTE_V3 = RESULTADOS / "ajuste_topes_v2.json"

SEMILLA = 2026
FRACCION_PRUEBA = 0.2
# Criterios del Gold Standard que respaldan cada dimensión del motor.
MAPA = {
    "estructura": ["V"],
    "claridad": ["C", "T", "N"],
    "atomicidad": ["S"],
    "estimabilidad": ["E", "I"],
    "criterios_ac": ["G", "T"],
}
REJILLA = (0.0, 0.5, 1.0, 1.5, 2.0)
MIN_DISPAROS = 4  # una regla con menos disparos conserva el tope del catálogo
# Mejora mínima (suma de error absoluto en niveles) para mover un tope, por HU etiquetada:
# la v3 usó 2,0 con 240 HU; se mantiene la misma exigencia relativa con más datos.
MARGEN_POR_HU = 2.0 / 240
# Validación cruzada del ajuste: un tope solo cambia si el cambio se repite en la mayoría.
PLIEGUES = 5
MIN_PLIEGUES = 3
PESO_MINIMO = 0.05
# Reglas cuyo tope no se ajusta con datos. EST005 (HU sin criterios): en v2 casi todas las HU
# sin criterios son además épicas o plantillas vacías, así que el ajuste le atribuiría a la
# falta de criterios una pérdida de estimabilidad que el catálogo (error 15) no establece.
TOPES_FIJOS = {"EST005"}


# ─── Datos ───────────────────────────────────────────────────────────────────


def cargar(ruta: Path, prefijo: str) -> list[dict]:
    data = json.loads(ruta.read_text(encoding="utf-8"))
    for i, it in enumerate(data):
        it["_id"] = str(it.get("id", f"{prefijo}-{i + 1:03d}"))
    return data


def cargar_v1() -> list[dict]:
    """Dataset v1 con la etiqueta C añadida desde su archivo aparte (por posición 1-300)."""
    data = cargar(V1, "v1")
    if V1_C.exists():
        etq = json.loads(V1_C.read_text(encoding="utf-8"))["etiquetas"]
        assert len(etq) == len(data), "etiquetas_C_v1.json no cubre las 300 HU de v1"
        for it, e in zip(data, etq, strict=True):
            assert it["titulo_hu"] == e["titulo_hu"], (it["titulo_hu"], e["titulo_hu"])
            it["C"] = e["C"]
    return data


def _estratificar(grupos: dict[tuple[str, str], list[str]]) -> set[str]:
    rng = random.Random(SEMILLA)
    prueba: set[str] = set()
    for clave in sorted(grupos):
        ids = sorted(grupos[clave])
        rng.shuffle(ids)
        prueba.update(ids[: round(len(ids) * FRACCION_PRUEBA)])
    return prueba


def particion_v2(data: list[dict]) -> tuple[set[str], set[str]]:
    """80/20 estratificada por (dominio, foco_lote). Determinista; la misma de la v3."""
    grupos: dict[tuple[str, str], list[int]] = defaultdict(list)
    for it in data:
        grupos[(it["dominio"], it["foco_lote"])].append(it["id"])
    rng = random.Random(SEMILLA)
    prueba: set[int] = set()
    for clave in sorted(grupos):
        ids = sorted(grupos[clave])
        rng.shuffle(ids)
        prueba.update(ids[: round(len(ids) * FRACCION_PRUEBA)])
    todos = {it["id"] for it in data}
    return {str(i) for i in todos - prueba}, {str(i) for i in prueba}


def particion_v1(data: list[dict]) -> tuple[set[str], set[str]]:
    """80/20 de v1 estratificada por (dominio, banda humana sin C). Determinista.

    La banda se calcula sin C para que la partición no dependa del etiquetado posterior.
    """
    grupos: dict[tuple[str, str], list[str]] = defaultdict(list)
    for it in data:
        crit = [c for c in "INVESTG" if c in it]
        gt = sum(it[c] for c in crit) / (2 * len(crit)) * 100
        grupos[(it["dominio"], banda(gt))].append(it["_id"])
    prueba = _estratificar(grupos)
    return {it["_id"] for it in data} - prueba, prueba


def conjuntos() -> dict[str, list[dict]]:
    v2 = cargar(V2, "v2")
    v1 = cargar_v1()
    tr2, te2 = particion_v2(v2)
    tr1, te1 = particion_v1(v1)
    cj = {
        "train_v2": [d for d in v2 if d["_id"] in tr2],
        "test_v2": [d for d in v2 if d["_id"] in te2],
        "train_v1": [d for d in v1 if d["_id"] in tr1],
        "test_v1": [d for d in v1 if d["_id"] in te1],
        "v1": v1,
        "v2": v2,
    }
    cj["train"] = cj["train_v2"] + cj["train_v1"]
    cj["test"] = cj["test_v2"] + cj["test_v1"]
    return cj


def etiquetas(it: dict) -> dict:
    crit = [c for c in "INVESTCG" if c in it]
    dims = {}
    for dim, cs in MAPA.items():
        cs = [c for c in cs if c in it]
        dims[dim] = sum(it[c] for c in cs) / (2 * len(cs)) * 100
    return {
        "global": sum(it[c] for c in crit) / (2 * len(crit)) * 100,
        "dims": dims,
        "criterios": {c: it[c] for c in crit},
    }


# ─── Evaluación ──────────────────────────────────────────────────────────────


def evaluar_dataset(items: list[dict], rubrica_nombre: str) -> list[dict]:
    rubrica = cargar_rubrica(rubrica_nombre)
    ruleset = HURuleSet(_load_nlp(), rubrica)
    filas = []
    for it in items:
        ca = (it.get("ca") or "").strip()
        r = evaluar_con(it["hu"], [ca] if ca else None, rubrica, ruleset)
        e = etiquetas(it)
        filas.append(
            {
                "id": it["_id"],
                "titulo": it["titulo_hu"],
                "hu": it["hu"],
                "gt": round(e["global"], 2),
                "gt_dims": {k: round(v, 2) for k, v in e["dims"].items()},
                "etq": e["criterios"],
                "pred": r["score_global"],
                "dims": r["scores_dimensiones"],
                "reglas": sorted({h["id_regla"] for h in r["hallazgos"]}),
                "disparadas": r["analisis_raw"].get(
                    "reglas_disparadas", sorted({h["id_regla"] for h in r["hallazgos"]})
                ),
                "errores": it.get("errores", []),
                "trampas": it.get("trampas", []),
            }
        )
    return filas


def pearson(a: list[float], b: list[float]) -> float:
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return num / den if den else float("nan")


def _rangos(v: list[float]) -> list[float]:
    orden = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and v[orden[j + 1]] == v[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            r[orden[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def banda(x: float) -> str:
    return "aprobada" if x >= 80 else ("revision" if x >= 60 else "rechazada")


def metricas(filas: list[dict]) -> dict:
    gt = [f["gt"] for f in filas]
    pr = [f["pred"] for f in filas]
    err = [p - g for p, g in zip(pr, gt, strict=True)]
    m = {
        "n": len(filas),
        "mae": st.mean(abs(e) for e in err),
        "rmse": st.mean(e * e for e in err) ** 0.5,
        "sesgo": st.mean(err),
        "pearson_r": pearson(gt, pr),
        "spearman_rho": pearson(_rangos(gt), _rangos(pr)),
        "band_accuracy": 100 * st.mean(banda(g) == banda(p) for g, p in zip(gt, pr, strict=True)),
        "media_pred": st.mean(pr),
        "sd_pred": st.pstdev(pr),
        "media_gt": st.mean(gt),
        "dims": {},
    }
    for dim in MAPA:
        g = [f["gt_dims"][dim] for f in filas]
        p = [f["dims"][dim] for f in filas]
        e = [x - y for x, y in zip(p, g, strict=True)]
        m["dims"][dim] = {
            "mae": st.mean(abs(x) for x in e),
            "sesgo": st.mean(e),
            "pearson_r": pearson(g, p),
            "media_pred": st.mean(p),
            "sd_pred": st.pstdev(p),
            "media_gt": st.mean(g),
        }
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()}


def imprimir_metricas(nombre: str, m: dict) -> None:
    print(
        f"\n== {nombre} (n={m['n']})  MAE={m['mae']:.2f} RMSE={m['rmse']:.2f} "
        f"sesgo={m['sesgo']:+.2f} pearson={m['pearson_r']:.3f} "
        f"spearman={m['spearman_rho']:.3f} banda={m['band_accuracy']:.1f}%"
    )
    for dim, d in m["dims"].items():
        print(
            f"   {dim:<14} MAE={d['mae']:6.2f} sesgo={d['sesgo']:+7.2f} "
            f"pearson={d['pearson_r']:.3f} media={d['media_pred']:5.1f} (humano {d['media_gt']:5.1f})"
        )


# ─── Ajuste de topes y pesos (solo con el 80 % de entrenamiento) ─────────────


def _nivel(disparadas: set[str], topes: dict[str, float]) -> float:
    return min([2.0] + [topes[r] for r in disparadas if r in topes])


def ajustar_topes(filas: list[dict], rubrica: dict) -> tuple[dict, list[str]]:
    """Descenso por coordenadas, por dimensión y criterio, sobre el error absoluto."""
    cambios: list[str] = []
    resultado: dict[str, dict[str, dict[str, float]]] = {}
    for dim, info in rubrica["dimensiones"].items():
        ids = [r["id"] for r in info["reglas"]]
        disparos = Counter(r for f in filas for r in f["disparadas"] if r in ids)
        resultado[dim] = {r["id"]: dict(r.get("topes", {})) for r in info["reglas"]}
        for c in info["criterios"]:
            topes = {r["id"]: float(r.get("topes", {}).get(c, 2)) for r in info["reglas"]}
            # Solo las HU que traen la etiqueta del criterio (todas, desde que v1 tiene C).
            datos = [(set(f["disparadas"]) & set(ids), f["etq"][c]) for f in filas if c in f["etq"]]
            margen = MARGEN_POR_HU * len(datos)

            def error(t: dict[str, float], datos: list = datos) -> float:
                return sum(abs(_nivel(d, t) - y) for d, y in datos)

            for _ in range(6):
                movido = False
                for rid in ids:
                    if disparos[rid] < MIN_DISPAROS or rid in TOPES_FIJOS:
                        continue
                    actual = error(topes)
                    mejor_v, mejor_e = topes[rid], actual
                    for v in REJILLA:
                        e = error({**topes, rid: v})
                        if e < mejor_e - 1e-9:
                            mejor_v, mejor_e = v, e
                    if mejor_v != topes[rid] and actual - mejor_e >= margen:
                        cambios.append(
                            f"{dim}/{c}: {rid} tope {topes[rid]:g} -> {mejor_v:g} "
                            f"(disparos={disparos[rid]}, error {actual:.1f} -> {mejor_e:.1f})"
                        )
                        topes[rid] = mejor_v
                        movido = True
                if not movido:
                    break
            for rid in ids:
                if topes[rid] < 2:
                    resultado[dim][rid][c] = topes[rid]
                else:
                    resultado[dim][rid].pop(c, None)
    return resultado, cambios


def puntuar(filas: list[dict], rubrica: dict, topes: dict) -> list[dict[str, float]]:
    salida = []
    for f in filas:
        d = set(f["disparadas"])
        fila = {}
        for dim, info in rubrica["dimensiones"].items():
            niveles = [
                _nivel(d, {rid: t[c] for rid, t in topes[dim].items() if c in t})
                for c in info["criterios"]
            ]
            fila[dim] = sum(niveles) / (2 * len(niveles)) * 100
        salida.append(fila)
    return salida


def ajustar_pesos(dims: list[dict[str, float]], gt: list[float], pesos: dict) -> dict:
    """Búsqueda por pares sobre el símplex (paso 0.01) minimizando el MAE global."""
    pesos = dict(pesos)

    def mae(p: dict[str, float]) -> float:
        return st.mean(abs(sum(d[k] * p[k] for k in p) - g) for d, g in zip(dims, gt, strict=True))

    mejor = mae(pesos)
    mejorado = True
    while mejorado:
        mejorado = False
        for a in pesos:
            for b in pesos:
                if a == b or pesos[b] - 0.01 < PESO_MINIMO - 1e-9:
                    continue
                cand = {**pesos, a: round(pesos[a] + 0.01, 2), b: round(pesos[b] - 0.01, 2)}
                e = mae(cand)
                if e < mejor - 1e-6:
                    pesos, mejor, mejorado = cand, e, True
    return pesos


def guardar_rubrica(nombre: str, rubrica: dict) -> None:
    ruta = RUBRICAS / nombre
    cabecera = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("#") and linea.strip():
            break
        cabecera.append(linea)
    cuerpo = yaml.safe_dump(rubrica, allow_unicode=True, sort_keys=False, width=110)
    ruta.write_text("\n".join(cabecera).rstrip() + "\n\n" + cuerpo, encoding="utf-8")


def _catalogo() -> tuple[dict, dict, dict]:
    """Rúbrica nueva con los topes y pesos de catálogo (antes de cualquier ajuste).

    El ajuste parte siempre del catálogo, no del resultado de un ajuste anterior (ni del de
    la v3): así repetirlo da el mismo resultado. El catálogo se toma del registro de la
    calibración de la v3 y, si no existe, de la propia rúbrica.
    """
    rubrica = cargar_rubrica(RUBRICA_NUEVA)
    previo = json.loads(AJUSTE_V3.read_text(encoding="utf-8")) if AJUSTE_V3.exists() else {}
    iniciales = previo.get("topes_iniciales") or {
        dim: {r["id"]: dict(r.get("topes", {})) for r in info["reglas"]}
        for dim, info in rubrica["dimensiones"].items()
    }
    pesos_ini = previo.get("pesos_iniciales") or {
        d: i["peso"] for d, i in rubrica["dimensiones"].items()
    }
    for dim, info in rubrica["dimensiones"].items():
        for r in info["reglas"]:
            r["topes"] = dict(iniciales[dim].get(r["id"], r.get("topes", {})))
    return rubrica, iniciales, pesos_ini


def _ajustar(filas: list[dict], rubrica: dict, pesos_ini: dict) -> tuple[dict, dict, list[str]]:
    topes, cambios = ajustar_topes(filas, rubrica)
    dims = puntuar(filas, rubrica, topes)
    pesos = ajustar_pesos(dims, [f["gt"] for f in filas], pesos_ini)
    return topes, pesos, cambios


def _diferencias(topes: dict, rubrica: dict, iniciales: dict) -> dict[str, tuple]:
    """Topes que quedaron distintos del catálogo: {«dim/crit: regla a -> b»: (dim, regla, crit)}."""
    dif = {}
    for dim, info in rubrica["dimensiones"].items():
        for r in info["reglas"]:
            for c in info["criterios"]:
                antes = float(iniciales[dim].get(r["id"], {}).get(c, 2))
                despues = float(topes[dim][r["id"]].get(c, 2))
                if antes != despues:
                    dif[f"{dim}/{c}: {r['id']} {antes:g} -> {despues:g}"] = (dim, r["id"], c)
    return dif


def _pliegues(n: int, k: int) -> list[list[int]]:
    orden = list(range(n))
    random.Random(SEMILLA).shuffle(orden)
    return [orden[i::k] for i in range(k)]


def _validacion_cruzada(
    train: list[dict], rubrica: dict, iniciales: dict, pesos_ini: dict, k: int = PLIEGUES
) -> tuple[Counter, list[float]]:
    """Ajusta en k-1 pliegues y mide en el restante. Cuenta en cuántos aparece cada cambio."""
    conteo: Counter = Counter()
    maes = []
    for fuera in _pliegues(len(train), k):
        excluidos = set(fuera)
        dentro = [f for i, f in enumerate(train) if i not in excluidos]
        topes, pesos, _ = _ajustar(dentro, rubrica, pesos_ini)
        conteo.update(list(_diferencias(topes, rubrica, iniciales)))
        val = [train[i] for i in fuera]
        dims = puntuar(val, rubrica, topes)
        pred = [sum(d[x] * pesos[x] for x in pesos) for d in dims]
        maes.append(st.mean(abs(p - f["gt"]) for p, f in zip(pred, val, strict=True)))
    return conteo, maes


def cmd_ajustar(aplicar: bool) -> None:
    rubrica, iniciales, pesos_ini = _catalogo()
    ruta_ajuste = RESULTADOS / f"ajuste_topes_{SUFIJO}.json"
    cj = conjuntos()
    train = evaluar_dataset(cj["train"], RUBRICA_NUEVA)
    topes, _, cambios = _ajustar(train, rubrica, pesos_ini)

    # Solo se aplican los cambios de tope que se repiten en la mayoría de pliegues de la
    # validación cruzada; el resto vuelve al catálogo y los pesos se reajustan con eso.
    conteo, _ = _validacion_cruzada(train, rubrica, iniciales, pesos_ini)
    revertidos = []
    for clave, (dim, rid, c) in _diferencias(topes, rubrica, iniciales).items():
        if conteo[clave] < MIN_PLIEGUES:
            revertidos.append(f"{clave} (solo en {conteo[clave]}/{PLIEGUES} pliegues)")
            inicial = iniciales[dim].get(rid, {})
            if c in inicial:
                topes[dim][rid][c] = inicial[c]
            else:
                topes[dim][rid].pop(c, None)
    pesos = ajustar_pesos(puntuar(train, rubrica, topes), [f["gt"] for f in train], pesos_ini)
    aplicados = [
        f"{k} (en {conteo[k]}/{PLIEGUES} pliegues)" for k in _diferencias(topes, rubrica, iniciales)
    ]

    print(f"\nMovimientos del ajuste: {len(cambios)}")
    for c in cambios:
        print("  ", c)
    print(f"Topes aplicados (estables en >= {MIN_PLIEGUES}/{PLIEGUES} pliegues): {len(aplicados)}")
    for c in aplicados:
        print("  ", c)
    print(f"Topes que vuelven al catálogo: {len(revertidos)}")
    for c in revertidos:
        print("  ", c)
    print("Pesos:", pesos_ini, "->", pesos)

    RESULTADOS.mkdir(exist_ok=True)
    ruta_ajuste.write_text(
        json.dumps(
            {
                "topes_iniciales": iniciales,
                "pesos_iniciales": pesos_ini,
                "topes": topes,
                "pesos": pesos,
                "cambios": cambios,
                "topes_aplicados": aplicados,
                "topes_revertidos": revertidos,
                "n_entrenamiento": len(train),
                "n_entrenamiento_v1": len(cj["train_v1"]),
                "n_entrenamiento_v2": len(cj["train_v2"]),
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    if not aplicar:
        print("\n(No se escribió la rúbrica; usa --aplicar.)")
        return
    for dim, info in rubrica["dimensiones"].items():
        info["peso"] = pesos[dim]
        n = len(info["criterios"])
        for r in info["reglas"]:
            r["topes"] = {c: (int(v) if v == int(v) else v) for c, v in topes[dim][r["id"]].items()}
            r["descuento"] = round(sum(2 - v for v in r["topes"].values()) / (2 * n), 2)
    guardar_rubrica(RUBRICA_NUEVA, rubrica)
    for clave in ("train", "train_v2", "train_v1"):
        imprimir_metricas(
            f"{clave} DESPUÉS del ajuste", metricas(evaluar_dataset(cj[clave], RUBRICA_NUEVA))
        )


def cmd_validar() -> None:
    """Validación cruzada sobre el 80 % de entrenamiento: ¿los topes son estables?

    Usa la puntuación por topes de `puntuar`, que reproduce la agregación del motor sin
    volver a correr spaCy por cada partición. No toca la rúbrica ni el 20 % de prueba.
    """
    rubrica, iniciales, pesos_ini = _catalogo()
    train = evaluar_dataset(conjuntos()["train"], RUBRICA_NUEVA)
    conteo, maes = _validacion_cruzada(train, rubrica, iniciales, pesos_ini)
    for j, mae in enumerate(maes, 1):
        print(f"pliegue {j}: MAE (puntuación por topes) = {mae:.2f}")
    print(f"\nMAE medio {st.mean(maes):.2f} ± {st.pstdev(maes):.2f}")
    print("Topes distintos del catálogo y en cuántos pliegues aparecen:")
    for c, n in conteo.most_common():
        print(f"  {n}/{PLIEGUES}  {c}")


# ─── Diagnóstico (solo entrenamiento) ────────────────────────────────────────


def cmd_diagnosticar(dim: str, n: int, conjunto: str = "train") -> None:
    assert conjunto.startswith("train"), "El diagnóstico solo mira HU de entrenamiento"
    filas = evaluar_dataset(conjuntos()[conjunto], RUBRICA_NUEVA)
    ids = {r["id"] for r in cargar_rubrica(RUBRICA_NUEVA)["dimensiones"][dim]["reglas"]}
    filas.sort(key=lambda f: -abs(f["dims"][dim] - f["gt_dims"][dim]))
    for f in filas[:n]:
        etq = " ".join(f"{c}{f['etq'][c]}" for c in MAPA[dim])
        print(
            f"\n[{f['id']}] {dim}: motor={f['dims'][dim]:.0f} humano={f['gt_dims'][dim]:.0f} "
            f"({etq}) reglas={sorted(set(f['disparadas']) & ids)} errores={f['errores']}"
        )
        print("   ", f["hu"][:400].replace("\n", " "))
        if f["trampas"]:
            print("    TRAMPAS:", f["trampas"])
    print("\nPrecisión por regla (media de la etiqueta de la dimensión cuando dispara):")
    por_regla: dict[str, list[float]] = defaultdict(list)
    for f in filas:
        for r in set(f["disparadas"]) & ids:
            por_regla[r].append(f["gt_dims"][dim])
    for r, v in sorted(por_regla.items()):
        print(f"   {r:<7} n={len(v):3d} etiqueta_media={st.mean(v):5.1f}")


# ─── Comparación rúbrica anterior vs nueva ───────────────────────────────────


def _tabla_dims(ant: list[dict], nue: list[dict]) -> list[str]:
    lineas = [
        f"  {'característica':<14} {'media ant':>9} {'media nue':>9} {'desv ant':>8} "
        f"{'desv nue':>8} {'HU cambian':>10} {'MAE ant':>8} {'MAE nue':>8} "
        f"{'r ant':>6} {'r nue':>6}"
    ]
    for dim in [*MAPA, "GLOBAL"]:
        if dim == "GLOBAL":
            a, b = [f["pred"] for f in ant], [f["pred"] for f in nue]
            g = [f["gt"] for f in ant]
        else:
            a, b = [f["dims"][dim] for f in ant], [f["dims"][dim] for f in nue]
            g = [f["gt_dims"][dim] for f in ant]
        cambian = sum(abs(x - y) >= 0.01 for x, y in zip(a, b, strict=True))
        mae_a = st.mean(abs(x - y) for x, y in zip(a, g, strict=True))
        mae_b = st.mean(abs(x - y) for x, y in zip(b, g, strict=True))
        lineas.append(
            f"  {dim:<14} {st.mean(a):>9.1f} {st.mean(b):>9.1f} {st.pstdev(a):>8.1f} "
            f"{st.pstdev(b):>8.1f} {cambian:>10d} {mae_a:>8.2f} {mae_b:>8.2f} "
            f"{pearson(g, a):>6.3f} {pearson(g, b):>6.3f}"
        )
    return lineas


def _linea_global(nombre: str, m: dict) -> str:
    return (
        f"  {nombre:<22} MAE={m['mae']:6.2f}  RMSE={m['rmse']:6.2f}  sesgo={m['sesgo']:+6.2f}  "
        f"Pearson={m['pearson_r']:.3f}  Spearman={m['spearman_rho']:.3f}  "
        f"acierto de banda={m['band_accuracy']:.1f} %"
    )


def cmd_comparar() -> None:
    cj = conjuntos()
    rub_nueva = cargar_rubrica(RUBRICA_NUEVA)
    nombres = {r["id"]: r["nombre"] for d in rub_nueva["dimensiones"].values() for r in d["reglas"]}
    rub_ant = cargar_rubrica(RUBRICA_ANTERIOR)
    titulos = {
        "test_v2": f"Dataset v2 — 20 % de PRUEBA ({len(cj['test_v2'])} HU que el ajuste nunca vio)",
        "test_v1": f"Dataset v1 — 20 % de PRUEBA ({len(cj['test_v1'])} HU que el ajuste nunca vio)",
        "test": f"PRUEBA combinada ({len(cj['test'])} HU)",
        "train_v2": f"Dataset v2 — 80 % de entrenamiento ({len(cj['train_v2'])} HU)",
        "train_v1": f"Dataset v1 — 80 % de entrenamiento ({len(cj['train_v1'])} HU)",
    }
    informe = [
        f"INFORME DE RECALIBRACION - RUBRICA {SUFIJO} ({rub_nueva['version']}) "
        "CON LOS DATASETS v1 Y v2",
        "=" * 64,
        "",
        f"Rubrica anterior: {RUBRICA_ANTERIOR} ({rub_ant['version']})   Rubrica nueva: "
        f"{RUBRICA_NUEVA} ({rub_nueva['version']})",
        "Etiqueta humana: suma de criterios INVEST + C + G (0-2) llevada a 0-100.",
        "En v1 la etiqueta C viene de etiquetas_C_v1.json, por eso las cifras de v1 de la",
        "rubrica anterior no coinciden con las de informe_recalibracion_v2.txt (sin C).",
        "Escala de salida: 0-100; bandas: aprobada >= 80, revision 60-79, rechazada < 60.",
        "",
    ]
    detalle: dict[str, list[dict]] = {}
    resumen: dict[str, dict] = {}
    for clave in titulos:
        ant = evaluar_dataset(cj[clave], RUBRICA_ANTERIOR)
        nue = evaluar_dataset(cj[clave], RUBRICA_NUEVA)
        m_ant, m_nue = metricas(ant), metricas(nue)
        resumen[clave] = {"rubrica_anterior": m_ant, "rubrica_nueva": m_nue}
        informe += [titulos[clave], "-" * len(titulos[clave])]
        informe += [_linea_global("rubrica anterior", m_ant), _linea_global("rubrica nueva", m_nue)]
        informe += ["", *_tabla_dims(ant, nue), ""]
        imprimir_metricas(f"{clave} · anterior", m_ant)
        imprimir_metricas(f"{clave} · nueva", m_nue)
        detalle[clave] = [
            {
                "id": a["id"],
                "titulo": a["titulo"],
                "conjunto": clave,
                "etiqueta_humana": a["gt"],
                "score_anterior": a["pred"],
                "score_nuevo": b["pred"],
                "cambio": round(b["pred"] - a["pred"], 2),
                "dims_anterior": a["dims"],
                "dims_nuevo": b["dims"],
                "reglas_anterior": a["reglas"],
                "reglas_nuevo": b["reglas"],
            }
            for a, b in zip(ant, nue, strict=True)
        ]

    # Criterio fijado antes de medir la prueba con la v4: no empeorar la prueba de v2 y
    # mejorar la de v1 respecto a la v3 con las mismas etiquetas.
    t2, t1 = resumen["test_v2"], resumen["test_v1"]
    condiciones = [
        ("prueba v2: MAE <= v3", t2["rubrica_nueva"]["mae"], t2["rubrica_anterior"]["mae"], "<="),
        ("prueba v2: banda >= 85 %", t2["rubrica_nueva"]["band_accuracy"], 85.0, ">="),
        ("prueba v1: MAE < v3", t1["rubrica_nueva"]["mae"], t1["rubrica_anterior"]["mae"], "<"),
        ("prueba v1: banda >= 84 %", t1["rubrica_nueva"]["band_accuracy"], 84.0, ">="),
    ]
    ops = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b}
    cumple = [ops[op](a, b) for _, a, b, op in condiciones]
    informe += ["CRITERIO DE ACEPTACION (fijado antes de medir la prueba)", "-" * 56]
    informe += [
        f"  [{'OK' if ok else 'NO'}] {txt}: {a:.2f} {op} {b:.2f}"
        for (txt, a, b, op), ok in zip(condiciones, cumple, strict=True)
    ]
    informe += [
        f"  Veredicto: {'se adopta la v4' if all(cumple) else 'NO se adopta; sigue la v3'}",
        "",
    ]
    informe += ["HU CON MAYOR CAMBIO DE CALIFICACION (600 HU)", "-" * 44]
    claves = ("test_v2", "test_v1", "train_v2", "train_v1")
    todas = sorted((d for c in claves for d in detalle[c]), key=lambda d: -abs(d["cambio"]))
    for d in todas[:15]:
        dims = ", ".join(
            f"{k} {d['dims_anterior'][k]:.0f}->{d['dims_nuevo'][k]:.0f}"
            for k in MAPA
            if abs(d["dims_anterior"][k] - d["dims_nuevo"][k]) >= 0.01
        )
        nuevas = [
            f"{r} {nombres.get(r, '')}" for r in d["reglas_nuevo"] if r not in d["reglas_anterior"]
        ]
        quitadas = [r for r in d["reglas_anterior"] if r not in d["reglas_nuevo"]]
        informe += [
            f"  {d['titulo'][:60]}  [{d['conjunto']}]",
            f"     anterior {d['score_anterior']:.1f} -> nuevo {d['score_nuevo']:.1f} "
            f"(cambio {d['cambio']:+.1f}); humano {d['etiqueta_humana']:.1f}",
            f"     dimensiones: {dims}",
            f"     reglas nuevas: {'; '.join(nuevas) or 'ninguna'}",
            f"     reglas que ya no aplican: {', '.join(quitadas) or 'ninguna'}",
            "",
        ]

    RESULTADOS.mkdir(exist_ok=True)
    tr2, te2 = particion_v2(cj["v2"])
    tr1, te1 = particion_v1(cj["v1"])
    (RESULTADOS / f"particion_80_20_{SUFIJO}.json").write_text(
        json.dumps(
            {
                "semilla": SEMILLA,
                "v2": {
                    "estratos": "dominio x foco_lote",
                    "entrenamiento": sorted(tr2),
                    "prueba": sorted(te2),
                },
                "v1": {
                    "estratos": "dominio x banda humana (sin C)",
                    "entrenamiento": sorted(tr1),
                    "prueba": sorted(te1),
                },
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    (RESULTADOS / f"comparacion_rubricas_{SUFIJO}.json").write_text(
        json.dumps({"resumen": resumen, "detalle": detalle}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    nue = [d for c in claves for d in detalle[c]]
    m_test = resumen["test"]["rubrica_nueva"]
    (RESULTADOS / f"baseline_evaluation_results_{SUFIJO}.json").write_text(
        json.dumps(
            {
                "datasets": [V1.name, V2.name],
                "rubrica": rub_nueva["version"],
                "nota": "Métricas sobre el 20 % de prueba combinado (v1 + v2); "
                "las listas cubren las 600 HU.",
                **{
                    k: m_test[k]
                    for k in ("mae", "rmse", "pearson_r", "spearman_rho", "band_accuracy")
                },
                "ids": [d["id"] for d in nue],
                "conjuntos": [d["conjunto"] for d in nue],
                "ground_truths": [d["etiqueta_humana"] for d in nue],
                "predictions": [d["score_nuevo"] for d in nue],
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    (RESULTADOS / f"informe_recalibracion_{SUFIJO}.txt").write_text(
        "\n".join(informe), encoding="utf-8"
    )
    print("\nResultados en", RESULTADOS)


def main() -> None:
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    conjuntos_validos = ["train", "test", "train_v1", "train_v2", "test_v1", "test_v2", "v1", "v2"]
    p = sub.add_parser("medir")
    p.add_argument("--conjunto", choices=conjuntos_validos, default="train")
    p.add_argument("--rubrica", default=RUBRICA_NUEVA)
    p = sub.add_parser("diagnosticar")
    p.add_argument("dimension", choices=list(MAPA))
    p.add_argument("-n", type=int, default=25)
    p.add_argument("--conjunto", choices=["train", "train_v1", "train_v2"], default="train")
    p = sub.add_parser("ajustar")
    p.add_argument("--aplicar", action="store_true")
    sub.add_parser("validar")
    sub.add_parser("comparar")
    args = ap.parse_args()

    if args.cmd == "medir":
        filas = evaluar_dataset(conjuntos()[args.conjunto], args.rubrica)
        imprimir_metricas(f"{args.conjunto} · {args.rubrica}", metricas(filas))
    elif args.cmd == "diagnosticar":
        cmd_diagnosticar(args.dimension, args.n, args.conjunto)
    elif args.cmd == "ajustar":
        cmd_ajustar(args.aplicar)
    elif args.cmd == "validar":
        cmd_validar()
    else:
        cmd_comparar()


if __name__ == "__main__":
    main()
