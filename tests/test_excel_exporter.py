import pytest
import io
import openpyxl
from core.excel_exporter import build_excel, _slugify
from core.result_builder import build_results


class TestBuildExcel:
    def _get_results(self, sample_scored_resumes):
        return build_results(sample_scored_resumes, 2)

    def test_returns_bytes_and_filename(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, filename = build_excel(results, "Google", "Software Engineer")
        assert isinstance(data, bytes)
        assert len(data) > 0
        assert isinstance(filename, str)
        assert filename.endswith(".xlsx")

    def test_filename_format(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        _, filename = build_excel(results, "Google", "Software Engineer")
        assert "google" in filename
        assert "software_engineer" in filename

    def test_has_two_sheets(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, _ = build_excel(results, "Google", "SWE")
        wb = openpyxl.load_workbook(io.BytesIO(data))
        assert "Summary" in wb.sheetnames
        assert "Detailed Reasoning" in wb.sheetnames

    def test_summary_sheet_has_all_resumes(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, _ = build_excel(results, "Google", "SWE")
        wb = openpyxl.load_workbook(io.BytesIO(data))
        ws = wb["Summary"]
        # header row + 4 resumes = 5 rows
        assert ws.max_row == len(results) + 1

    def test_reasoning_sheet_has_all_resumes(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, _ = build_excel(results, "Google", "SWE")
        wb = openpyxl.load_workbook(io.BytesIO(data))
        ws = wb["Detailed Reasoning"]
        assert ws.max_row == len(results) + 1

    def test_reasoning_sheet_has_strengths_and_gaps_columns(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, _ = build_excel(results, "Google", "SWE")
        wb = openpyxl.load_workbook(io.BytesIO(data))
        ws = wb["Detailed Reasoning"]
        headers = [ws.cell(row=1, column=c).value for c in range(1, 6)]
        assert any("Plus Points" in (h or "") for h in headers)
        assert any("Gaps" in (h or "") or "Rejected" in (h or "") for h in headers)

    def test_verdict_in_summary(self, sample_scored_resumes):
        results = self._get_results(sample_scored_resumes)
        data, _ = build_excel(results, "Google", "SWE")
        wb = openpyxl.load_workbook(io.BytesIO(data))
        ws = wb["Summary"]
        verdicts = [ws.cell(row=r, column=4).value for r in range(2, ws.max_row + 1)]
        assert "Selected" in verdicts
        assert "Rejected" in verdicts


class TestSlugify:
    def test_spaces_to_underscores(self):
        assert _slugify("Software Engineer") == "software_engineer"

    def test_lowercase(self):
        assert _slugify("GOOGLE") == "google"

    def test_special_chars_removed(self):
        result = _slugify("C++ Developer!")
        assert "!" not in result

    def test_multiple_spaces(self):
        result = _slugify("Data  Science")
        assert "__" not in result
