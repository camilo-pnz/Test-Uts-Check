"""
Genera app/nlp/corpus/dominio_hu.json a partir del dataset Gold Standard (300 HU).

El artefacto alimenta el blindaje de entradas (app/core/input_guard.py):
  - vocabulario: palabras de contenido vistas en >= 3 historias/criterios del dataset.
  - centroides: vector medio (spaCy) de historias, criterios y títulos.
  - trigramas: trigramas de caracteres frecuentes en el léxico español de spaCy.

Uso (desde backend/):  python scripts/build_dominio_hu.py
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import spacy

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.core.input_guard import MIN_DOC_FREQ, MIN_TRIGRAM_FREQ, palabras_contenido  # noqa: E402

DATASET = BACKEND.parent / "DataSet" / "prompts_Dataset_v1" / "dataset_completo_300_hu.json"
SALIDA = BACKEND / "app" / "nlp" / "corpus" / "dominio_hu.json"


def main() -> None:
    nlp = spacy.load("es_core_news_md")
    data = json.loads(DATASET.read_text(encoding="utf-8"))

    historias = [x["hu"] for x in data]
    titulos = [re.sub(r"^HU-\d+\s*", "", x.get("titulo_hu") or "") for x in data]
    criterios = [
        linea.strip()
        for x in data
        for linea in (x.get("ca") or "").splitlines()
        if len(linea.split()) >= 3
    ]

    frecuencia: Counter[str] = Counter()
    for texto in historias + criterios + titulos:
        frecuencia.update(set(palabras_contenido(nlp, texto)))
    vocabulario = sorted(w for w, c in frecuencia.items() if c >= MIN_DOC_FREQ)

    def centroide(textos: list[str]) -> list[float]:
        vectores = []
        for texto in textos:
            vs = [
                nlp.vocab[w].vector
                for w in palabras_contenido(nlp, texto)
                if nlp.vocab.has_vector(w)
            ]
            if vs:
                vectores.append(np.mean(vs, axis=0))
        return [round(float(v), 5) for v in np.mean(vectores, axis=0)]

    trigramas: Counter[str] = Counter()
    for key in nlp.vocab.vectors.keys():
        palabra = nlp.vocab.strings[key].lower()
        if re.fullmatch(r"[a-záéíóúüñ]{3,}", palabra):
            marcada = f"^{palabra}$"
            trigramas.update(marcada[i : i + 3] for i in range(len(marcada) - 2))

    artefacto = {
        "fuente": DATASET.name,
        "vocabulario": vocabulario,
        "centroides": {
            "historia": centroide(historias),
            "criterio": centroide(criterios),
            "titulo": centroide(titulos),
        },
        "trigramas": sorted(t for t, c in trigramas.items() if c >= MIN_TRIGRAM_FREQ),
    }
    SALIDA.write_text(json.dumps(artefacto, ensure_ascii=False), encoding="utf-8")
    print(f"{SALIDA.name}: {len(vocabulario)} palabras, {len(artefacto['trigramas'])} trigramas")


if __name__ == "__main__":
    main()
