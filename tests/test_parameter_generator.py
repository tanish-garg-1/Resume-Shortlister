import pytest
import json
from unittest.mock import patch
from core.parameter_generator import generate_parameters, _normalize_weights, _clean_json


VALID_PARAMS = [
    {"name": "Technical Skills", "weight": 40, "description": "Coding ability."},
    {"name": "Experience", "weight": 35, "description": "Years in the field."},
    {"name": "Communication", "weight": 25, "description": "Written and verbal skills."},
]


class TestGenerateParameters:
    @patch("core.parameter_generator.chat_with_fallback", return_value=json.dumps(VALID_PARAMS))
    def test_returns_list(self, _):
        result = generate_parameters("Google", "SWE", "Some context")
        assert isinstance(result, list)
        assert len(result) > 0

    @patch("core.parameter_generator.chat_with_fallback", return_value=json.dumps(VALID_PARAMS))
    def test_weights_sum_to_100(self, _):
        result = generate_parameters("Google", "SWE", "Some context")
        assert sum(p["weight"] for p in result) == 100

    @patch("core.parameter_generator.chat_with_fallback", return_value=json.dumps(VALID_PARAMS))
    def test_each_param_has_required_fields(self, _):
        result = generate_parameters("Google", "SWE", "Some context")
        for p in result:
            assert "name" in p
            assert "weight" in p
            assert "description" in p

    @patch("core.parameter_generator.chat_with_fallback", side_effect=RuntimeError("API error"))
    def test_api_failure_raises(self, _):
        with pytest.raises(RuntimeError):
            generate_parameters("Google", "SWE", "context")

    @patch("core.parameter_generator.GROQ_API_KEY", None)
    def test_missing_api_key_raises(self):
        with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
            generate_parameters("Google", "SWE", "context")


class TestNormalizeWeights:
    def test_already_100(self):
        params = [{"name": "A", "weight": 60}, {"name": "B", "weight": 40}]
        result = _normalize_weights(params)
        assert sum(p["weight"] for p in result) == 100

    def test_rescales_to_100(self):
        params = [{"name": "A", "weight": 50}, {"name": "B", "weight": 50}, {"name": "C", "weight": 50}]
        result = _normalize_weights(params)
        assert sum(p["weight"] for p in result) == 100

    def test_zero_weight_raises(self):
        params = [{"name": "A", "weight": 0}]
        with pytest.raises(ValueError):
            _normalize_weights(params)


class TestCleanJson:
    def test_strips_markdown_fences(self):
        raw = "```json\n[]\n```"
        result = _clean_json(raw)
        assert "```" not in result

    def test_plain_json_unchanged(self):
        raw = '[{"name": "A"}]'
        assert _clean_json(raw) == raw
