import json
import re
from pathlib import Path

source_path = Path("DataSet/dataset_completo_300_hu_v2.json")
data = json.loads(source_path.read_text(encoding="utf-8"))

print(f"Total elementos cargados: {len(data)}")

reordered = []
for idx, item in enumerate(data, start=1):
    orig_title = item.get("titulo_hu", "")
    # Extraer el texto del título sin el prefijo HU-XX
    clean_title = re.sub(r"^HU[-\s]*\d+[:\s.-]*", "", orig_title).strip()

    # Nuevo identificador secuencial de 1 a 300 con formato HU-001 a HU-300
    new_hu_code = f"HU-{idx:03d}"
    new_title = f"{new_hu_code} {clean_title}"

    # Construir nuevo dict con id secuencial al inicio y id_lote_original preservado
    new_item = {
        "id": idx,
        "titulo_hu": new_title,
        "id_lote_original": re.search(r"^HU[-\s]*\d+", orig_title).group(0)
        if re.search(r"^HU[-\s]*\d+", orig_title)
        else f"HU-{idx}",
    }

    # Copiar el resto de campos en su orden original
    for k, v in item.items():
        if k not in ("id", "titulo_hu"):
            new_item[k] = v

    reordered.append(new_item)

print(
    f"Primer elemento: id={reordered[0]['id']}, titulo={reordered[0]['titulo_hu']}, original={reordered[0]['id_lote_original']}"
)
print(
    f"Elemento 50: id={reordered[49]['id']}, titulo={reordered[49]['titulo_hu']}, original={reordered[49]['id_lote_original']}"
)
print(
    f"Elemento 51: id={reordered[50]['id']}, titulo={reordered[50]['titulo_hu']}, original={reordered[50]['id_lote_original']}"
)
print(
    f"Elemento 100: id={reordered[99]['id']}, titulo={reordered[99]['titulo_hu']}, original={reordered[99]['id_lote_original']}"
)
print(
    f"Elemento 101: id={reordered[100]['id']}, titulo={reordered[100]['titulo_hu']}, original={reordered[100]['id_lote_original']}"
)
print(
    f"Último elemento: id={reordered[-1]['id']}, titulo={reordered[-1]['titulo_hu']}, original={reordered[-1]['id_lote_original']}"
)

# Guardar en las 3 rutas del proyecto
destinations = [
    Path("DataSet/dataset_completo_300_hu_v2.json"),
    Path("DataSet/prompts_Dataset_v2/dataset_completo_300_hu_v2.json"),
    Path("DataSet/prompts_Dataset_v2/Data/dataset_completo_300_hu_v2.json"),
]

for dest in destinations:
    dest.write_text(json.dumps(reordered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Guardado exitosamente en: {dest}")

print("Listo!")
