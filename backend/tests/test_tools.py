import pytest

from app.agent.calculator import CalculationError, evaluate
from app.agent.tools import build_tools, calculator, format_search_results
from app.core.config import Settings


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("2 + 2 * 3", 8),
        ("(2 + 2) * 3", 12),
        ("-4 ** 2", -16),
        ("7 // 2", 3),
        ("1250 * 0.15", 187.5),
    ],
)
def test_calculator_evaluates_arithmetic(expr, expected):
    assert evaluate(expr) == expected


@pytest.mark.parametrize(
    "expr",
    ["__import__('os').system('ls')", "open('x')", "2 ** 1000000", "1/0", "x + 1", "2 +"],
)
def test_calculator_rejects_unsafe_or_invalid_input(expr):
    with pytest.raises(CalculationError):
        evaluate(expr)


def test_calculator_tool_returns_errors_as_text_for_the_model():
    assert calculator.invoke({"expression": "1/0"}) == "Error: division by zero"


def test_web_search_is_only_enabled_with_an_api_key():
    names = lambda s: {t.name for t in build_tools(s)}  # noqa: E731
    assert "web_search" not in names(Settings(tavily_api_key=None))
    assert "web_search" in names(Settings(tavily_api_key="key"))


def test_format_search_results():
    out = format_search_results(
        [{"title": "FastAPI", "url": "https://fastapi.tiangolo.com", "content": "Fast\nweb"}]
    )
    assert out == "[1] FastAPI\nhttps://fastapi.tiangolo.com\nFast web"
    assert format_search_results([]) == "No results."
