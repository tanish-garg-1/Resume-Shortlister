import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import fitz


@pytest.fixture
def sample_pdf_bytes():
    """Creates a minimal valid PDF in memory with extractable text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "John Doe\nSoftware Engineer\n5 years experience in Python and cloud infrastructure.")
    buf = doc.tobytes()
    doc.close()
    return buf


@pytest.fixture
def empty_pdf_bytes():
    """Creates a valid PDF with no text content."""
    doc = fitz.open()
    doc.new_page()
    buf = doc.tobytes()
    doc.close()
    return buf


@pytest.fixture
def sample_resume_dict(sample_pdf_bytes):
    return {
        "filename": "john_doe.pdf",
        "display_name": "John Doe",
        "text": "John Doe\nSoftware Engineer\n5 years experience in Python and cloud infrastructure.",
        "bytes": sample_pdf_bytes,
        "valid": True,
        "message": "OK",
    }


@pytest.fixture
def sample_parameters():
    return [
        {"name": "Technical Skills", "weight": 40, "description": "Relevant technical expertise."},
        {"name": "Experience", "weight": 35, "description": "Years and depth of relevant experience."},
        {"name": "Communication", "weight": 25, "description": "Clarity and professionalism."},
    ]


@pytest.fixture
def sample_scored_resumes():
    return [
        {"filename": "alice.pdf", "display_name": "Alice Smith", "score": 88.0, "strengths": ["Strong Python skills.", "Led major projects."], "gaps": ["No AWS experience."]},
        {"filename": "bob.pdf", "display_name": "Bob Jones", "score": 72.0, "strengths": ["Good communication."], "gaps": ["Limited cloud experience.", "No certifications."]},
        {"filename": "carol.pdf", "display_name": "Carol White", "score": 91.0, "strengths": ["Excellent system design.", "Top performer."], "gaps": ["Minor gap in frontend skills."]},
        {"filename": "dave.pdf", "display_name": "Dave Brown", "score": 60.0, "strengths": ["Eager learner."], "gaps": ["Junior level.", "Missing key skills."]},
    ]
