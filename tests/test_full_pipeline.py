"""
End-to-end pipeline test using mock resumes from tests/test_mock_resumes/.
Falls back to generated PDFs if no files are placed there.
All LLM and web search calls are mocked.
"""
import pytest
import json
import os
import fitz
from unittest.mock import patch, MagicMock

from core.pdf_extractor import validate_pdfs, extract_all_texts
from core.parameter_generator import generate_parameters
from core.resume_scorer import score_all_resumes
from core.result_builder import build_results, split_by_verdict
from core.excel_exporter import build_excel


MOCK_RESUMES_DIR = os.path.join(os.path.dirname(__file__), "test_mock_resumes")

SAMPLE_PARAMS = [
    {"name": "Technical Skills", "weight": 40, "description": "Coding ability."},
    {"name": "Experience", "weight": 35, "description": "Years in the field."},
    {"name": "Communication", "weight": 25, "description": "Clarity of expression."},
]

SAMPLE_SCORE = {
    "score": 80,
    "parameter_scores": [
        {"name": "Technical Skills", "score": 8},
        {"name": "Experience", "score": 7},
        {"name": "Communication", "score": 9},
    ],
    "strengths": ["Strong technical background.", "Good communication skills."],
    "gaps": ["No AWS certifications.", "Limited large-company experience."],
}


def _make_in_memory_pdf(name: str) -> tuple:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), f"Candidate: {name}\nExperience: 5 years\nSkills: Python, ML, Cloud")
    buf = doc.tobytes()
    doc.close()

    mock = MagicMock()
    mock.name = f"{name.lower().replace(' ', '_')}.pdf"
    mock.read.return_value = buf
    return mock


def _load_mock_files():
    """Load real PDFs from test_mock_resumes/ or generate 3 in-memory PDFs."""
    pdf_files = []
    if os.path.isdir(MOCK_RESUMES_DIR):
        for fname in os.listdir(MOCK_RESUMES_DIR):
            if fname.lower().endswith(".pdf"):
                full_path = os.path.join(MOCK_RESUMES_DIR, fname)
                with open(full_path, "rb") as f:
                    content = f.read()
                mock = MagicMock()
                mock.name = fname
                mock.read.return_value = content
                pdf_files.append(mock)

    if len(pdf_files) < 2:
        pdf_files = [_make_in_memory_pdf(n) for n in ["Alice Smith", "Bob Jones", "Carol White"]]

    return pdf_files


def _groq_mock_for_scoring(num_resumes: int) -> list:
    batch = []
    for i in range(num_resumes):
        entry = {**SAMPLE_SCORE, "candidate_index": i + 1, "score": 80 - i * 10}
        batch.append(entry)
    return batch


def _tavily_mock():
    mock_client = MagicMock()
    mock_client.search.side_effect = [
        {"results": [{"content": "Google is a leading tech company."}]},
        {"results": [{"content": "SWE role requires Python, system design."}]},
    ]
    return mock_client


@patch("core.web_searcher.TavilyClient")
@patch("core.parameter_generator.chat_with_fallback")
@patch("core.resume_scorer.chat_with_fallback")
def test_full_pipeline(mock_scorer_chat, mock_param_chat, MockTavily):
    MockTavily.return_value = _tavily_mock()
    mock_param_chat.return_value = json.dumps(SAMPLE_PARAMS)
    files = _load_mock_files()
    mock_scorer_chat.return_value = json.dumps(_groq_mock_for_scoring(len(files)))

    # 1. Files already loaded above for mock setup
    assert len(files) >= 2, "Need at least 2 resumes for the pipeline."

    # 2. Validate PDFs
    all_valid, validation_results = validate_pdfs(files)
    assert all_valid, f"PDF validation failed: {[r for r in validation_results if not r['valid']]}"

    # 3. Extract text
    extracted = extract_all_texts(validation_results)
    assert len(extracted) == len(files)
    for e in extracted:
        assert len(e["text"]) > 0

    # 4. Web search
    from core.web_searcher import search_company_and_role
    web_summary = search_company_and_role("Google", "Software Engineer")
    assert isinstance(web_summary, str)

    # 5. Generate parameters
    params = generate_parameters("Google", "Software Engineer", web_summary)
    assert len(params) >= 3
    assert sum(p["weight"] for p in params) == 100

    # 6. Score all resumes in one batch call
    scored = score_all_resumes(extracted, params, "Google", "Software Engineer", web_summary)
    assert len(scored) == len(extracted)
    for result in scored:
        assert 0 <= result["score"] <= 100
        assert isinstance(result["strengths"], list)
        assert isinstance(result["gaps"], list)

    # 7. Build results
    shortlist_count = len(files) - 1
    results = build_results(scored, shortlist_count)
    assert len(results) == len(files)

    selected, rejected = split_by_verdict(results)
    assert len(selected) == shortlist_count
    assert len(rejected) == len(files) - shortlist_count

    # Selected appear before rejected
    verdicts = [r["verdict"] for r in results]
    assert verdicts.index("Rejected") > verdicts.index("Selected")

    # 8. Excel export
    excel_bytes, filename = build_excel(results, "Google", "Software Engineer")
    assert len(excel_bytes) > 0
    assert "google" in filename
    assert filename.endswith(".xlsx")

    print(f"\n[PIPELINE TEST PASSED] {len(files)} resumes processed, {shortlist_count} shortlisted.")
