from datetime import UTC, datetime

import httpx
from langchain_core.tools import BaseTool, tool

from app.agent.calculator import CalculationError, evaluate
from app.core.config import Settings

TAVILY_URL = "https://api.tavily.com/search"


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression such as '(12.5 * 4) / 3'.
    Supports + - * / // % ** and parentheses."""
    try:
        return str(evaluate(expression))
    except CalculationError as exc:
        return f"Error: {exc}"


@tool
def current_time() -> str:
    """Return the current UTC date and time in ISO 8601 format."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def make_web_search(api_key: str, max_results: int = 5) -> BaseTool:
    @tool
    async def web_search(query: str) -> str:
        """Search the web for up-to-date information. Returns titles, URLs and snippets."""
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                res = await client.post(
                    TAVILY_URL,
                    json={"api_key": api_key, "query": query, "max_results": max_results},
                )
                res.raise_for_status()
        except httpx.HTTPError as exc:
            return f"Error: web search failed ({exc.__class__.__name__})"
        return format_search_results(res.json().get("results", []))

    return web_search


def format_search_results(results: list[dict]) -> str:
    if not results:
        return "No results."
    lines = []
    for i, r in enumerate(results, 1):
        snippet = (r.get("content") or "").replace("\n", " ")[:400]
        lines.append(f"[{i}] {r.get('title', 'Untitled')}\n{r.get('url', '')}\n{snippet}")
    return "\n\n".join(lines)


def build_tools(settings: Settings) -> list[BaseTool]:
    tools: list[BaseTool] = [calculator, current_time]
    if settings.tavily_api_key:
        tools.append(make_web_search(settings.tavily_api_key))
    return tools
