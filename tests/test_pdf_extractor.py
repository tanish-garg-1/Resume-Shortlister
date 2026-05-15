import pytest
import fitz
from unittest.mock import MagicMock
from core.pdf_extractor import validate_pdfs, extract_all_texts, _make_display_name


def _make_mock_file(name: str, content: bytes):
    mock = MagicMock()
    mock.name = name
    mock.read.return_value = content
    return mock


class TestValidatePdfs:
    def test_valid_pdfs(self, sample_pdf_bytes):
        files = [_make_mock_file("resume.pdf", sample_pdf_bytes)]
        all_valid, results = validate_pdfs(files)
        assert all_valid is True
        assert results[0]["valid"] is True
        assert results[0]["filename"] == "resume.pdf"

    def test_corrupted_pdf(self):
        files = [_make_mock_file("bad.pdf", b"not a pdf at all")]
        all_valid, results = validate_pdfs(files)
        assert all_valid is False
        assert results[0]["valid"] is False
        assert "bad.pdf" in results[0]["filename"]

    def test_empty_file(self):
        files = [_make_mock_file("empty.pdf", b"")]
        all_valid, results = validate_pdfs(files)
        assert all_valid is False
        assert results[0]["valid"] is False

    def test_mixed_valid_invalid(self, sample_pdf_bytes):
        files = [
            _make_mock_file("good.pdf", sample_pdf_bytes),
            _make_mock_file("bad.pdf", b"garbage"),
        ]
        all_valid, results = validate_pdfs(files)
        assert all_valid is False
        assert results[0]["valid"] is True
        assert results[1]["valid"] is False

    def test_multiple_valid(self, sample_pdf_bytes):
        files = [_make_mock_file(f"resume{i}.pdf", sample_pdf_bytes) for i in range(3)]
        all_valid, results = validate_pdfs(files)
        assert all_valid is True
        assert len(results) == 3


class TestExtractAllTexts:
    def test_extracts_text(self, sample_resume_dict):
        extracted = extract_all_texts([sample_resume_dict])
        assert len(extracted) == 1
        assert "John Doe" in extracted[0]["text"]
        assert extracted[0]["filename"] == "john_doe.pdf"

    def test_empty_pdf_raises(self, empty_pdf_bytes):
        record = {
            "filename": "empty.pdf",
            "valid": True,
            "message": "OK",
            "bytes": empty_pdf_bytes,
        }
        with pytest.raises(RuntimeError, match="empty.pdf"):
            extract_all_texts([record])

    def test_display_name_generated(self, sample_resume_dict):
        extracted = extract_all_texts([sample_resume_dict])
        assert extracted[0]["display_name"] == "John Doe"


class TestMakeDisplayName:
    def test_underscores(self):
        assert _make_display_name("tanish_resume.pdf") == "Tanish Resume"

    def test_hyphens(self):
        assert _make_display_name("john-doe.pdf") == "John Doe"

    def test_plain(self):
        assert _make_display_name("alice.pdf") == "Alice"

    def test_mixed(self):
        assert _make_display_name("my_resume_2024.pdf") == "My Resume 2024"
