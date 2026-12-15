import io
import zipfile
from pathlib import PurePosixPath
from pypdf import PdfReader
from docx import Document

SUPPORTED = {'.pdf', '.docx', '.txt'}


def extract(data: bytes, filename: str, max_chars: int = 2_000_000) -> list[dict]:
    extension = PurePosixPath(filename).suffix.lower()
    if extension == '.pdf':
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted or len(reader.pages) > 500:
            raise ValueError('PDF chiffré ou supérieur à 500 pages')
        pages = [{'page': i + 1, 'text': p.extract_text() or ''} for i, p in enumerate(reader.pages)]
    elif extension == '.docx':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(x.file_size for x in archive.infolist()) > 40 * 1024 * 1024:
                raise ValueError('DOCX décompressé trop volumineux')
        document = Document(io.BytesIO(data))
        text = '\n'.join(p.text for p in document.paragraphs)
        text += '\n' + '\n'.join(' | '.join(c.text for c in r.cells) for t in document.tables for r in t.rows)
        pages = [{'page': None, 'text': text}]
    elif extension == '.txt':
        pages = [{'page': None, 'text': data.decode('utf-8-sig')}]
    else:
        raise ValueError('Formats acceptés : PDF, DOCX, TXT UTF-8')
    if sum(len(p['text']) for p in pages) > max_chars:
        raise ValueError('Texte extrait trop volumineux')
    if not any(p['text'].strip() for p in pages):
        raise ValueError('Aucun texte exploitable ; effectuer un OCR local pour les PDF scannés')
    return pages


def chunk(pages: list[dict], size: int, overlap: int) -> list[dict]:
    if not 0 <= overlap < size:
        raise ValueError('Chevauchement invalide')
    result = []
    for page in pages:
        text = page['text'].strip()
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            # Prefer a word boundary while retaining a guaranteed advancing window.
            if end < len(text):
                boundary = text.rfind(' ', start + size // 2, end)
                if boundary > start + overlap:
                    end = boundary
            part = text[start:end].strip()
            if part:
                result.append({'text': part, 'page': page['page'], 'offset': start, 'index': len(result)})
            if end == len(text):
                break
            start = end - overlap
    return result
