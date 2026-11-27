"""
Impacto de la propuesta S12 (CA016, CA017, C017) sobre las 600 HU del Gold Standard.

Uso (desde backend/, con el .venv activado):
  python scripts/medir_propuesta_s12.py

Compara la rúbrica v3 activa con una copia en memoria que añade las reglas de
app/nlp/rubrica/propuesta_s12.yml. No modifica rúbricas, datasets ni resultados.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import yaml

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))

import calibrar_rubrica as cal  # noqa: E402

from app.nlp.evaluator import _load_nlp, cargar_rubrica, evaluar_con  # noqa: E402
from app.nlp.rules import HURuleSet  # noqa: E402

PROPUESTA = BACKEND / "app" / "nlp" / "rubrica" / "propuesta_s12.yml"
REGLAS = ("CA016", "CA017", "C017")


def rubrica_con_propuesta(base: dict) -> dict:
    """Copia de la rúbrica con las reglas de propuesta_s12.yml añadidas (no escribe nada)."""
    nueva = copy.deepcopy(base)
    propuesta = yaml.safe_load(PROPUESTA.read_text(encoding="utf-8"))
    for dim, info in propuesta["dimensiones"].items():
        nueva["dimensiones"][dim]["reglas"].extend(info["reglas"])
    return nueva


def evaluar(items: list[dict], rubrica: dict) -> list[dict]:
    ruleset = HURuleSet(_load_nlp(), rubrica)
    filas = []
    for it in items:
        ca = (it.get("ca") or "").strip()
        r = evaluar_con(it["hu"], [ca] if ca else None, rubrica, ruleset)
        e = cal.etiquetas(it)
        filas.append(
            {
                "id": it["_id"],
                "gt": round(e["global"], 2),
                "gt_dims": {k: round(v, 2) for k, v in e["dims"].items()},
                "pred": r["score_global"],
                "dims": r["scores_dimensiones"],
                "reglas": {h["id_regla"] for h in r["hallazgos"]},
            }
        )
    return filas


def main() -> None:
    base = cargar_rubrica("rubrica_v3.yml")
    nueva = rubrica_con_propuesta(base)
    cj = cal.conjuntos()
    for nombre in ("v1", "v2", "test"):
        a = evaluar(cj[nombre], base)
        b = evaluar(cj[nombre], nueva)
        ma, mb = cal.metricas(a), cal.metricas(b)
        disparos = {r: sum(1 for f in b if r in f["reglas"]) for r in REGLAS}
        cambios = sum(1 for x, y in zip(a, b, strict=True) if x["pred"] != y["pred"])
        print(
            f"{nombre:5} n={ma['n']:3}  MAE v3={ma['mae']:.3f} -> +S12={mb['mae']:.3f}  "
            f"banda v3={ma['band_accuracy']:.1f}% -> {mb['band_accuracy']:.1f}%  "
            f"HU cambiadas={cambios}  disparos={disparos}"
        )
        for x, y in zip(a, b, strict=True):
            if x["pred"] != y["pred"]:
                print(
                    f"   {x['id']}: gt={x['gt']:.1f} v3={x['pred']:.1f} -> {y['pred']:.1f} "
                    f"{sorted(y['reglas'] - x['reglas'])}"
                )


if __name__ == "__main__":
    main()
