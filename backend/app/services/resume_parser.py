import io
import re
import zipfile

from fastapi import HTTPException
from pypdf import PdfReader

from app.schemas.resume import ParsedResume

PDF_MAGIC = b"%PDF"
MAX_DOCX_UNCOMPRESSED = 25 * 1024 * 1024
MAX_DOCX_ENTRIES = 5000

SECTION_NAMES = {
    "summary": {"summary", "professional summary", "profile", "objective", "about"},
    "skills": {"skills", "core skills", "technical skills", "competencies", "expertise"},
    "experience": {"experience", "work experience", "employment", "professional experience", "work history"},
    "projects": {"projects", "selected projects", "portfolio"},
    "education": {"education", "academic background", "qualifications"},
    "certifications": {"certifications", "certificates", "licenses"},
}


def parse_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise HTTPException(400, "Password-protected PDFs are not supported.")
        if len(reader.pages) > 100:
            raise HTTPException(413, "PDF has too many pages to process safely.")
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Could not read this PDF. It may be corrupted or password protected.")


def parse_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if len(infos) > MAX_DOCX_ENTRIES or sum(item.file_size for item in infos) > MAX_DOCX_UNCOMPRESSED:
                raise HTTPException(413, "DOCX contents exceed the safe processing limit.")
            if "word/document.xml" not in archive.namelist():
                raise HTTPException(400, "The uploaded DOCX does not contain a document.")
        from docx import Document

        document = Document(io.BytesIO(data))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        return "\n".join(paragraphs)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Could not read this DOCX file.")


def extract_text(filename: str, data: bytes) -> str:
    # Use both the file signature and the declared extension; neither alone is trusted.
    extension = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if PDF_MAGIC in data[:1024] and extension == "pdf":
        text = parse_pdf(data)
    elif extension == "docx" and zipfile.is_zipfile(io.BytesIO(data)):
        text = parse_docx(data)
    else:
        raise HTTPException(400, "Only valid PDF or DOCX files are allowed; file content must match its extension.")

    text = text.strip()
    if len(text) < 100:
        raise HTTPException(400, "Not enough text found. If your resume is scanned, upload a text-based PDF instead.")
    return text[:100_000]


def parse_resume(text: str) -> ParsedResume:
    lines = [line.strip(" \t•*-\u2022") for line in text.splitlines() if line.strip()]
    buckets: dict[str, list[str]] = {name: [] for name in SECTION_NAMES}
    current: str | None = None
    unsectioned: list[str] = []
    for line in lines:
        heading = re.sub(r"[:\s]+$", "", line).strip().lower()
        heading = re.sub(r"\s*\([^)]*\)$", "", heading)
        matched = next((key for key, names in SECTION_NAMES.items() if heading in names), None)
        if matched:
            current = matched
            continue
        if current:
            buckets[current].append(line)
        else:
            unsectioned.append(line)

    email = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, flags=re.I)
    phone = re.search(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)", text)
    name = None
    if unsectioned:
        candidate = unsectioned[0].split("|")[0].strip()
        if not re.search(r"@|\d", candidate) and 1 <= len(candidate.split()) <= 5:
            name = candidate[:120]
    summary = " ".join(buckets["summary"]).strip()
    if not summary and unsectioned:
        summary = " ".join(unsectioned[1:4]).strip()

    def unique(values: list[str], cap: int = 40) -> list[str]:
        return list(dict.fromkeys(v.strip() for v in values if v.strip()))[:cap]

    skill_text = " ".join(buckets["skills"])
    skills = unique(re.split(r"[,;|•\n]+", skill_text))
    if not skills:
        skills = unique(extract_skill_terms(text))
    return ParsedResume(
        contact={"name": name, "email": email.group(0) if email else None, "phone": phone.group(0).strip() if phone else None},
        summary=summary[:2500],
        skills=skills,
        experience=unique(buckets["experience"]),
        projects=unique(buckets["projects"]),
        education=unique(buckets["education"]),
        certifications=unique(buckets["certifications"]),
    )


SKILL_TERMS = (
    "Python", "Java", "JavaScript", "TypeScript", "React", "SQL", "FastAPI", "Docker", "AWS", "Excel",
    "Power BI", "Tableau", "Financial Modeling", "Accounting", "Budgeting", "Forecasting", "Payroll",
    "Recruiting", "Talent Acquisition", "Employee Relations", "Figma", "User Research", "UI/UX", "SEO",
    "Content Marketing", "Campaign Management", "Salesforce", "CRM", "Negotiation", "Customer Success",
    "Patient Care", "Clinical Documentation", "HIPAA", "Supply Chain", "Operations", "Project Management",
    "Communication", "Leadership", "Data Analysis", "Analytics", "Google Analytics", "Illustrator", "Photoshop",
)


def extract_skill_terms(text: str) -> list[str]:
    found = []
    for skill in SKILL_TERMS:
        if re.search(rf"(?<![\w]){re.escape(skill)}(?![\w])", text, re.IGNORECASE):
            found.append(skill)
    return found[:40]
