
from io import BytesIO
from importlib import import_module
from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def extract_text(filename: str, file_content: bytes) -> str:
    """Extract text from a supported document."""

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("File is too large. Maximum size is 10 MB.")

    if not file_content:
        raise ValueError("The uploaded file is empty.")

    if extension == ".pdf":
        try:
            pdf_module = import_module("fitz")
        except ModuleNotFoundError as exc:
            raise ValueError(
                "PDF support is unavailable. Install the PyMuPDF package."
            ) from exc

        with pdf_module.open(stream=file_content, filetype="pdf") as pdf:
            text = "\n".join(page.get_text() for page in pdf)

    elif extension == ".docx":
        try:
            document_module = import_module("docx")
        except ModuleNotFoundError as exc:
            raise ValueError(
                "DOCX support is unavailable. Install the python-docx package."
            ) from exc

        document = document_module.Document(BytesIO(file_content))

        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]

        table_text = []
        for table in document.tables:
            for row in table.rows:
                table_text.append(" | ".join(cell.text for cell in row.cells))

        text = "\n".join(paragraphs + table_text)

    else:
        try:
            text = file_content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = file_content.decode("cp1252", errors="replace")

    text = text.strip()

    if not text:
        raise ValueError(
            "No readable text found. Scanned PDFs may need OCR support."
        )

    return text
