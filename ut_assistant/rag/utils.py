import re
import unicodedata
from typing import List, Tuple, Dict


def normalize_question(s: str) -> str:
    s = s.strip().lower()
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")  # quita acentos
    s = re.sub(r"[^a-z0-9áéíóúñü\s]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def simple_chunk(text: str, max_chars: int = 1200, overlap: int = 150) -> List[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    out, buf = [], ""
    for p in paras:
        if len(buf) + len(p) + 1 <= max_chars:
            buf = (buf + "\n" + p).strip()
        else:
            if buf:
                out.append(buf)
            tail = buf[-overlap:] if overlap and len(buf) > overlap else ""
            buf = (tail + "\n" + p).strip()
    if buf:
        out.append(buf)
    return out


def extract_text_from_pdf(fileobj) -> Tuple[str, Dict]:
    from pypdf import PdfReader
    reader = PdfReader(fileobj)
    text, meta = [], {"pages": len(reader.pages)}
    for i, page in enumerate(reader.pages, start=1):
        t = page.extract_text() or ""
        text.append(f"\n\n[[p:{i}]]\n{t}")
    return "\n".join(text), meta

def extract_text_from_docx(fileobj) -> Tuple[str, Dict]:
    import docx
    doc = docx.Document(fileobj)
    text = "\n".join(p.text for p in doc.paragraphs)
    return text, {}