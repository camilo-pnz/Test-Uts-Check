"""Convierte los documentos Markdown de docs/ a Word (.docx) con imágenes, tablas y listas.

Uso: python docs/scripts/md_a_docx.py docs/MANUAL_USUARIO.md [más archivos...]
Requiere python-docx. Genera el .docx junto a cada .md (carpeta docs/word/).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

VERDE = RGBColor(0x2F, 0x6B, 0x3A)
ANCHO_IMAGEN = Cm(16)

PATRON_INLINE = re.compile(
    r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))"
)


def agregar_inline(parrafo, texto: str, negrita: bool = False) -> None:
    """Agrega texto con **negrita**, *cursiva*, `código` y [enlaces](url)."""
    for trozo in PATRON_INLINE.split(texto):
        if not trozo:
            continue
        if trozo.startswith("**") and trozo.endswith("**"):
            run = parrafo.add_run(trozo[2:-2])
            run.bold = True
        elif trozo.startswith("`") and trozo.endswith("`"):
            run = parrafo.add_run(trozo[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x5C, 0x2D, 0x91)
            run.bold = negrita
        elif trozo.startswith("[") and "](" in trozo:
            etiqueta = trozo[1 : trozo.index("](")]
            run = parrafo.add_run(etiqueta)
            run.font.color.rgb = VERDE
            run.bold = negrita
        elif trozo.startswith("*") and trozo.endswith("*") and len(trozo) > 2:
            run = parrafo.add_run(trozo[1:-1])
            run.italic = True
            run.bold = negrita
        else:
            run = parrafo.add_run(trozo)
            run.bold = negrita


def sombrear(celda, color: str) -> None:
    props = celda._tc.get_or_add_tcPr()
    sombra = OxmlElement("w:shd")
    sombra.set(qn("w:val"), "clear")
    sombra.set(qn("w:color"), "auto")
    sombra.set(qn("w:fill"), color)
    props.append(sombra)


def agregar_tabla(doc: Document, filas: list[list[str]]) -> None:
    encabezado, cuerpo = filas[0], filas[2:]  # filas[1] es el separador |---|
    tabla = doc.add_table(rows=1, cols=len(encabezado))
    tabla.style = "Table Grid"
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, texto in enumerate(encabezado):
        celda = tabla.rows[0].cells[i]
        celda.text = ""
        agregar_inline(celda.paragraphs[0], texto, negrita=True)
        sombrear(celda, "DDEBD5")
    for fila in cuerpo:
        celdas = tabla.add_row().cells
        for i in range(len(encabezado)):
            celdas[i].text = ""
            agregar_inline(celdas[i].paragraphs[0], fila[i] if i < len(fila) else "")
    for fila in tabla.rows:
        for celda in fila.cells:
            for p in celda.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    if run.font.size is None:
                        run.font.size = Pt(9.5)
    doc.add_paragraph()


def separar_celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def convertir(ruta_md: Path, carpeta_salida: Path) -> Path:
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)
    for seccion in doc.sections:
        seccion.left_margin = seccion.right_margin = Cm(2.5)
        seccion.top_margin = seccion.bottom_margin = Cm(2.2)
    for nivel in range(1, 4):
        doc.styles[f"Heading {nivel}"].font.color.rgb = VERDE

    lineas = ruta_md.read_text(encoding="utf-8").splitlines()
    i = 0
    en_contenido = False
    while i < len(lineas):
        linea = lineas[i]
        sin_espacio = linea.strip()

        # El índice con enlaces internos no aporta en Word
        if sin_espacio == "## Contenido":
            en_contenido = True
            i += 1
            continue
        if en_contenido:
            if sin_espacio.startswith("## ") or sin_espacio == "---" and i > 0 and not lineas[i - 1].strip():
                en_contenido = False
                if sin_espacio == "---":
                    i += 1
                    continue
            else:
                i += 1
                continue

        if sin_espacio.startswith("```"):
            bloque = []
            i += 1
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i])
                i += 1
            p = doc.add_paragraph()
            run = p.add_run("\n".join(bloque))
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)
            p.paragraph_format.left_indent = Cm(0.5)
            sombra = OxmlElement("w:shd")
            sombra.set(qn("w:val"), "clear")
            sombra.set(qn("w:fill"), "F2F4F1")
            p._p.get_or_add_pPr().append(sombra)
            i += 1
            continue

        if sin_espacio.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                filas.append(separar_celdas(lineas[i]))
                i += 1
            if len(filas) >= 2:
                agregar_tabla(doc, filas)
            continue

        imagen = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", sin_espacio)
        if imagen:
            ruta_img = (ruta_md.parent / imagen.group(2)).resolve()
            if ruta_img.exists():
                doc.add_picture(str(ruta_img), width=ANCHO_IMAGEN)
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                pie = doc.add_paragraph()
                run = pie.add_run(f"Figura: {imagen.group(1)}")
                run.italic = True
                run.font.size = Pt(9)
                pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        titulo = re.match(r"^(#{1,4})\s+(.*)", sin_espacio)
        if titulo:
            nivel = len(titulo.group(1))
            texto = re.sub(r"[*`]", "", titulo.group(2))
            if nivel == 1:
                doc.add_heading(texto, level=0)
            else:
                doc.add_heading(texto, level=min(nivel - 1, 3))
            i += 1
            continue

        if sin_espacio == "---":
            i += 1
            continue

        if sin_espacio.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            agregar_inline(p, sin_espacio.lstrip("> ").strip())
            for run in p.runs:
                run.font.color.rgb = RGBColor(0x44, 0x55, 0x44)
            i += 1
            continue

        viñeta = re.match(r"^(\s*)[-*]\s+(.*)", linea)
        if viñeta:
            estilo_lista = "List Bullet 2" if len(viñeta.group(1)) >= 2 else "List Bullet"
            p = doc.add_paragraph(style=estilo_lista)
            agregar_inline(p, viñeta.group(2))
            i += 1
            continue

        numerada = re.match(r"^(\s*)\d+\.\s+(.*)", linea)
        if numerada:
            estilo_lista = "List Number 2" if len(numerada.group(1)) >= 2 else "List Number"
            p = doc.add_paragraph(style=estilo_lista)
            agregar_inline(p, numerada.group(2))
            i += 1
            continue

        if sin_espacio:
            p = doc.add_paragraph()
            agregar_inline(p, sin_espacio)
        i += 1

    carpeta_salida.mkdir(parents=True, exist_ok=True)
    destino = carpeta_salida / (ruta_md.stem + ".docx")
    doc.save(destino)
    return destino


if __name__ == "__main__":
    for nombre in sys.argv[1:]:
        md = Path(nombre)
        print("ok", convertir(md, md.parent / "word"))
