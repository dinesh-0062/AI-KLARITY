import io
from fastapi import HTTPException
from pypdf import PdfReader

PDF_MAGIC = b"%PDF"
DOCX_MAGIC = b"PK"  # docx ek zip file hoti hai


def parse_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        raise HTTPException(400, "Could not read this PDF. It may be corrupted or password protected.")


def parse_docx(data: bytes) -> str:
    try:
        from docx import Document
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    except Exception:
        raise HTTPException(400, "Could not read this DOCX file.")


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf") and data.startswith(PDF_MAGIC):
        text = parse_pdf(data)
    elif name.endswith(".docx") and data.startswith(DOCX_MAGIC):
        text = parse_docx(data)
    else:
        raise HTTPException(400, "Only valid PDF or DOCX files are allowed.")

    text = text.strip()
    if len(text) < 100:
        raise HTTPException(
            400,
            "Not enough text found. If your resume is a scanned image, upload a text-based PDF instead.",
        )
    return text