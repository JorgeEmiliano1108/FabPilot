"""Genera PDFs pequeños con texto para las pruebas, sin dependencias de sistema."""
from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def pdf_con_texto(textos: list[str]) -> bytes:
    escritor = PdfWriter()
    for texto in textos:
        pagina = escritor.add_blank_page(width=612, height=792)
        contenido = DecodedStreamObject()
        seguro = texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        contenido.set_data(f"BT /F1 12 Tf 72 720 Td ({seguro}) Tj ET".encode())
        pagina[NameObject("/Contents")] = escritor._add_object(contenido)
        fuente = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        recursos = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): escritor._add_object(fuente)})})
        pagina[NameObject("/Resources")] = recursos
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()
