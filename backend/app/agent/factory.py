from collections.abc import Callable
from typing import Any

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from app.agent.tools import build_tools
from app.core.config import Settings

# A compiled LangGraph agent; typed loosely because its generic signature is verbose.
Agent = Any
AgentFactory = Callable[[], Agent]


def build_agent(settings: Settings) -> Agent:
    """ReAct-style tool-calling agent: the model decides when to call tools, loops until done."""
    model = init_chat_model(settings.llm_model, temperature=settings.llm_temperature)
    return create_agent(model, build_tools(settings), system_prompt=settings.system_prompt)
