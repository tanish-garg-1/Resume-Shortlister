from tavily import TavilyClient
from config import TAVILY_API_KEY
from utils.logger import log_web_search, log_error


def search_company_and_role(company_name: str, job_profile: str) -> str:
    """
    Uses Tavily to search for company overview and job role requirements.
    Returns a combined summary string.
    Raises RuntimeError on API failure.
    """
    if not TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY is not set in .env file.")

    client = TavilyClient(api_key=TAVILY_API_KEY)

    query1 = f"{company_name} company overview culture values"
    query2 = f"{job_profile} at {company_name} requirements skills responsibilities"

    try:
        result1 = client.search(query=query1, max_results=3)
        result2 = client.search(query=query2, max_results=3)
    except Exception as e:
        log_error("Web Search", e, {"company": company_name, "role": job_profile})
        raise RuntimeError(f"Tavily web search failed: {e}") from e

    def _extract_content(search_result: dict) -> str:
        parts = []
        for r in search_result.get("results", []):
            content = r.get("content", "")
            if content:
                parts.append(content)
        return " ".join(parts)

    summary1 = _extract_content(result1)
    summary2 = _extract_content(result2)
    combined = f"Company Info:\n{summary1}\n\nJob Role Info:\n{summary2}"

    log_web_search(query1, query2, combined)
    return combined
