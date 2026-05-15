import pytest
from core.result_builder import build_results, split_by_verdict


class TestBuildResults:
    def test_top_n_selected(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        selected = [r for r in results if r["verdict"] == "Selected"]
        assert len(selected) == 2

    def test_correct_top_n_by_score(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        selected = [r for r in results if r["verdict"] == "Selected"]
        scores = [r["score"] for r in selected]
        # carol (91) and alice (88) should be selected
        assert 91.0 in scores
        assert 88.0 in scores

    def test_selected_appear_first(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        verdicts = [r["verdict"] for r in results]
        last_selected = max(i for i, v in enumerate(verdicts) if v == "Selected")
        first_rejected = min(i for i, v in enumerate(verdicts) if v == "Rejected")
        assert last_selected < first_rejected

    def test_all_fields_present(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        for r in results:
            assert "filename" in r
            assert "display_name" in r
            assert "score" in r
            assert "strengths" in r
            assert "gaps" in r
            assert "verdict" in r

    def test_shortlist_one(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 1)
        selected = [r for r in results if r["verdict"] == "Selected"]
        assert len(selected) == 1
        assert selected[0]["score"] == 91.0

    def test_rejected_count(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        rejected = [r for r in results if r["verdict"] == "Rejected"]
        assert len(rejected) == 2


class TestSplitByVerdict:
    def test_split_correct(self, sample_scored_resumes):
        results = build_results(sample_scored_resumes, 2)
        selected, rejected = split_by_verdict(results)
        assert len(selected) == 2
        assert len(rejected) == 2
        assert all(r["verdict"] == "Selected" for r in selected)
        assert all(r["verdict"] == "Rejected" for r in rejected)
