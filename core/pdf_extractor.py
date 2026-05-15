import fitz
from utils.logger import log_pdf_validation, log_extraction, log_error


def _extract_text_from_pdf(file_bytes: bytes, filename: str) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    if doc.is_encrypted:
        raise ValueError(f"'{filename}' is password-protected and cannot be read.")
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text("text"))
    full_text = "\n".join(text_parts).strip()
    if not full_text:
        raise ValueError(f"'{filename}' appears to be empty or contains no extractable text (may be image-only).")
    return full_text


def validate_pdfs(uploaded_files: list) -> tuple[bool, list[dict]]:
    """
    Validates all uploaded PDF files.
    Returns (all_valid, results) where results is a list of dicts with
    keys: filename, valid, message, bytes (only if valid).
    """
    results = []
    for uf in uploaded_files:
        filename = uf.name
        try:
            file_bytes = uf.read()
            if len(file_bytes) == 0:
                raise ValueError(f"'{filename}' is an empty file.")
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            if doc.is_encrypted:
                raise ValueError(f"'{filename}' is password-protected.")
            if doc.page_count == 0:
                raise ValueError(f"'{filename}' has no pages.")
            results.append({"filename": filename, "valid": True, "message": "OK", "bytes": file_bytes})
        except Exception as e:
            log_error("PDF Validation", e, {"file": filename})
            results.append({"filename": filename, "valid": False, "message": str(e)})

    log_pdf_validation(results)
    all_valid = all(r["valid"] for r in results)
    return all_valid, results


def extract_all_texts(validated_results: list[dict]) -> list[dict]:
    """
    Extracts text from all validated PDFs.
    Returns list of dicts: filename, display_name, text.
    """
    extracted = []
    for r in validated_results:
        filename = r["filename"]
        try:
            text = _extract_text_from_pdf(r["bytes"], filename)
            display_name = _make_display_name(filename)
            extracted.append({"filename": filename, "display_name": display_name, "text": text})
        except Exception as e:
            log_error("PDF Extraction", e, {"file": filename})
            raise RuntimeError(f"Failed to extract text from '{filename}': {e}") from e

    log_extraction(extracted)
    return extracted


def _make_display_name(filename: str) -> str:
    name = filename.replace(".pdf", "").replace("_", " ").replace("-", " ")
    return name.title()
