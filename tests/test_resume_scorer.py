import pytest
import json
from unittest.mock import patch
from core.resume_scorer import score_resume, score_all_resumes


VALID_SCORE_RESPONSE = {
    "score": 85,
    "parameter_scores": [
        {"name": "Technical Skills", "score": 9},
        {"name": "Experience", "score": 8},
        {"name": "Communication", "score": 7},
    ],
    "strengths": [
        "Strong Python background directly relevant to the role.",
        "Completed internship at a reputable company.",
    ],
    "gaps": [
        "No AWS certifications found.",
        "Limited experience at large-scale companies.",
    ],
}

BATCH_RESPONSE = [
    {
        "candidate_index": 1,
        "filename": "john_doe.pdf",
        "score": 87,
        "parameter_scores": [{"name": "Technical Skills", "score": 9}],
        "strengths": ["Strong Python skills."],
        "gaps": ["No cloud certs."],
    },
    {
        "candidate_index": 2,
        "filename": "jane_smith.pdf",
        "score": 62,
        "parameter_scores": [{"name": "Technical Skills", "score": 6}],
        "strengths": ["Good communication."],
        "gaps": ["Lacks backend experience.", "No relevant projects."],
    },
]


# ── Single resume scorer (kept for unit tests) ──────────────────────────────

class TestScoreResume:
    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(VALID_SCORE_RESPONSE))
    def test_returns_score_in_range(self, _, sample_resume_dict, sample_parameters):
        result = score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")
        assert 0 <= result["score"] <= 100

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(VALID_SCORE_RESPONSE))
    def test_returns_strengths_and_gaps(self, _, sample_resume_dict, sample_parameters):
        result = score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")
        assert isinstance(result["strengths"], list)
        assert isinstance(result["gaps"], list)
        assert len(result["strengths"]) > 0
        assert len(result["gaps"]) > 0

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(VALID_SCORE_RESPONSE))
    def test_returns_filename_and_display_name(self, _, sample_resume_dict, sample_parameters):
        result = score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")
        assert result["filename"] == "john_doe.pdf"
        assert result["display_name"] == "John Doe"

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps({"score": 150, "strengths": [], "gaps": []}))
    def test_score_clamped_above_100(self, _, sample_resume_dict, sample_parameters):
        result = score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")
        assert result["score"] == 100.0

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps({"score": -10, "strengths": [], "gaps": []}))
    def test_score_clamped_below_0(self, _, sample_resume_dict, sample_parameters):
        result = score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")
        assert result["score"] == 0.0

    @patch("core.resume_scorer.chat_with_fallback", side_effect=RuntimeError("timeout"))
    def test_api_failure_raises(self, _, sample_resume_dict, sample_parameters):
        with pytest.raises(RuntimeError, match="john_doe.pdf"):
            score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")

    @patch("core.resume_scorer.GROQ_API_KEY", None)
    def test_missing_api_key_raises(self, sample_resume_dict, sample_parameters):
        with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
            score_resume(sample_resume_dict, sample_parameters, "Google", "SWE", "context")


# ── Batch scorer ─────────────────────────────────────────────────────────────

class TestScoreAllResumes:
    def _two_resumes(self, sample_resume_dict):
        r2 = {**sample_resume_dict, "filename": "jane_smith.pdf", "display_name": "Jane Smith"}
        return [sample_resume_dict, r2]

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(BATCH_RESPONSE))
    def test_returns_correct_count(self, _, sample_resume_dict, sample_parameters):
        results = score_all_resumes(self._two_resumes(sample_resume_dict), sample_parameters, "Google", "SWE", "context")
        assert len(results) == 2

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(BATCH_RESPONSE))
    def test_scores_are_different(self, _, sample_resume_dict, sample_parameters):
        results = score_all_resumes(self._two_resumes(sample_resume_dict), sample_parameters, "Google", "SWE", "context")
        assert results[0]["score"] != results[1]["score"]

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps(BATCH_RESPONSE))
    def test_all_fields_present(self, _, sample_resume_dict, sample_parameters):
        results = score_all_resumes(self._two_resumes(sample_resume_dict), sample_parameters, "Google", "SWE", "context")
        for r in results:
            assert "filename" in r
            assert "display_name" in r
            assert "score" in r
            assert "strengths" in r
            assert "gaps" in r

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps([
        {**BATCH_RESPONSE[0], "score": 150},
        {**BATCH_RESPONSE[1], "score": -5},
    ]))
    def test_scores_clamped(self, _, sample_resume_dict, sample_parameters):
        results = score_all_resumes(self._two_resumes(sample_resume_dict), sample_parameters, "Google", "SWE", "context")
        assert results[0]["score"] == 100.0
        assert results[1]["score"] == 0.0

    @patch("core.resume_scorer.chat_with_fallback", return_value=json.dumps([BATCH_RESPONSE[0]]))
    def test_wrong_count_retries_and_raises(self, _, sample_resume_dict, sample_parameters):
        with pytest.raises(RuntimeError):
            score_all_resumes(self._two_resumes(sample_resume_dict), sample_parameters, "Google", "SWE", "context")

    @patch("core.resume_scorer.GROQ_API_KEY", None)
    def test_missing_api_key_raises(self, sample_resume_dict, sample_parameters):
        with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
            score_all_resumes([sample_resume_dict], sample_parameters, "Google", "SWE", "context")
