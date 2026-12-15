"""Regression cases for the ingestion branch; no external service required."""
import io
import pytest
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from app.extraction import chunk, extract


def docx_bytes(document):
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def test_docx_preserves_paragraph_table_paragraph_order():
    document = Document()
    document.add_paragraph('Avant : modèles de services')
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = 'IaaS'
    table.cell(0, 1).text = 'Infrastructure'
    table.cell(1, 0).text = 'PaaS'
    table.cell(1, 1).text = 'Plateforme'
    document.add_paragraph('Après : responsabilités du client')
    pages = extract(docx_bytes(document), 'cours.docx')
    assert pages == [{'page': None, 'text':
        'Avant : modèles de services\nIaaS | Infrastructure\nPaaS | Plateforme\nAprès : responsabilités du client'}]


def test_docx_multiple_tables_and_empty_paragraph_keep_their_position():
    document = Document()
    document.add_table(rows=1, cols=1).cell(0, 0).text = 'Premier tableau'
    document.add_paragraph('')
    document.add_paragraph('Explication intermédiaire')
    document.add_table(rows=1, cols=1).cell(0, 0).text = 'Deuxième tableau'
    document.add_paragraph('Conclusion')
    result = extract(docx_bytes(document), 'cours.DOCX')[0]['text']
    assert result.splitlines() == ['Premier tableau', '', 'Explication intermédiaire', 'Deuxième tableau', 'Conclusion']


def test_utf8_bom_accents_and_arabic_are_preserved():
    original = 'Élasticité, réseau et déploiement. الحوسبة السحابية'
    assert extract(original.encode('utf-8-sig'), 'cours.TXT') == [{'page': None, 'text': original}]


def test_pdf_pages_and_chunk_provenance_survive_extraction():
    writer = PdfWriter()
    font = writer._add_object(DictionaryObject({NameObject('/Type'): NameObject('/Font'),
        NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')}))
    for text in (b'IaaS Infrastructure', b'Kubernetes Services'):
        page = writer.add_blank_page(width=300, height=300)
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
            DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf 20 200 Td (' + text + b') Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
    buffer = io.BytesIO()
    writer.write(buffer)
    pages = extract(buffer.getvalue(), 'cours.pdf')
    segments = chunk(pages, 100, 20)
    assert [(p['page'], p['text'].strip()) for p in pages] == [(1, 'IaaS Infrastructure'), (2, 'Kubernetes Services')]
    assert [s['page'] for s in segments] == [1, 2]


def test_pdf_without_text_requires_local_ocr():
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    stream = io.BytesIO()
    writer.write(stream)
    with pytest.raises(ValueError, match='OCR local'):
        extract(stream.getvalue(), 'scan.pdf')


@pytest.mark.parametrize('size,overlap', [(120, 0), (120, 20), (120, 119)])
def test_long_text_has_no_gaps_and_keeps_technical_content(size, overlap):
    original = 'kubectl-get-services--namespace-cloud-' * 80
    parts = chunk([{'page': 3, 'text': original}], size, overlap)
    rebuilt = parts[0]['text'] + ''.join(p['text'][overlap:] for p in parts[1:])
    assert rebuilt == original
    assert all(0 < len(p['text']) <= size and p['page'] == 3 for p in parts)
