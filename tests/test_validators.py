import pytest
from utils.validators import validate_file_count, validate_shortlist_count, validate_text_inputs


class TestValidateFileCount:
    def test_valid_min(self):
        ok, msg = validate_file_count(2)
        assert ok is True
        assert msg == ""

    def test_valid_max(self):
        ok, msg = validate_file_count(10)
        assert ok is True

    def test_valid_middle(self):
        ok, msg = validate_file_count(5)
        assert ok is True

    def test_below_min(self):
        ok, msg = validate_file_count(1)
        assert ok is False
        assert "2" in msg

    def test_zero_files(self):
        ok, msg = validate_file_count(0)
        assert ok is False

    def test_above_max(self):
        ok, msg = validate_file_count(11)
        assert ok is False
        assert "10" in msg


class TestValidateShortlistCount:
    def test_valid(self):
        ok, msg = validate_shortlist_count(3, 5)
        assert ok is True

    def test_equal_to_total(self):
        ok, msg = validate_shortlist_count(5, 5)
        assert ok is False
        assert "less than" in msg

    def test_greater_than_total(self):
        ok, msg = validate_shortlist_count(6, 5)
        assert ok is False

    def test_zero(self):
        ok, msg = validate_shortlist_count(0, 5)
        assert ok is False

    def test_one_valid(self):
        ok, msg = validate_shortlist_count(1, 2)
        assert ok is True

    def test_one_of_one_invalid(self):
        ok, msg = validate_shortlist_count(1, 1)
        assert ok is False


class TestValidateTextInputs:
    def test_valid(self):
        ok, msg = validate_text_inputs("Google", "Software Engineer")
        assert ok is True

    def test_empty_company(self):
        ok, msg = validate_text_inputs("", "Software Engineer")
        assert ok is False
        assert "company" in msg.lower()

    def test_empty_role(self):
        ok, msg = validate_text_inputs("Google", "")
        assert ok is False
        assert "job profile" in msg.lower()

    def test_whitespace_only(self):
        ok, msg = validate_text_inputs("  ", "  ")
        assert ok is False

    def test_both_empty(self):
        ok, msg = validate_text_inputs("", "")
        assert ok is False
