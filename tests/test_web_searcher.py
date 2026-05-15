import pytest
from unittest.mock import patch, MagicMock
from core.web_searcher import search_company_and_role


class TestSearchCompanyAndRole:
    def _mock_tavily(self, content1="Company info.", content2="Role info."):
        mock_client = MagicMock()
        mock_client.search.side_effect = [
            {"results": [{"content": content1}]},
            {"results": [{"content": content2}]},
        ]
        return mock_client

    @patch("core.web_searcher.TavilyClient")
    def test_successful_search(self, MockClient):
        MockClient.return_value = self._mock_tavily("Google is a tech company.", "SWE requires Python.")
        result = search_company_and_role("Google", "Software Engineer")
        assert "Google" in result or "tech" in result
        assert "Python" in result or "SWE" in result

    @patch("core.web_searcher.TavilyClient")
    def test_returns_combined_string(self, MockClient):
        MockClient.return_value = self._mock_tavily("A", "B")
        result = search_company_and_role("Company", "Role")
        assert isinstance(result, str)
        assert len(result) > 0

    @patch("core.web_searcher.TavilyClient")
    def test_api_failure_raises(self, MockClient):
        mock_client = MagicMock()
        mock_client.search.side_effect = Exception("API timeout")
        MockClient.return_value = mock_client
        with pytest.raises(RuntimeError, match="Tavily"):
            search_company_and_role("Google", "Engineer")

    @patch("core.web_searcher.TavilyClient")
    def test_empty_results_handled(self, MockClient):
        mock_client = MagicMock()
        mock_client.search.side_effect = [{"results": []}, {"results": []}]
        MockClient.return_value = mock_client
        result = search_company_and_role("X", "Y")
        assert isinstance(result, str)

    @patch("core.web_searcher.TAVILY_API_KEY", None)
    def test_missing_api_key_raises(self):
        with pytest.raises(RuntimeError, match="TAVILY_API_KEY"):
            search_company_and_role("Google", "Engineer")
