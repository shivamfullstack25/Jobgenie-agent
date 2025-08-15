from langchain_openai import ChatOpenAI
from loguru import logger

from app.core.config import get_settings

settings = get_settings()


def create_base_llm(model: str = "gpt-4-turbo", temperature: float = 0.7) -> ChatOpenAI:
    """Create base LLM client for agents."""
    if not settings.openai_api_key:
        logger.warning("OPENAI_API_KEY not set. Agent functionality will be limited.")
        raise ValueError("OpenAI API key is required for agent functionality")
    
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=settings.openai_api_key,
    )


def create_agent_config(name: str, description: str, model: str = "gpt-4-turbo") -> dict:
    """Create standardized agent configuration."""
    return {
        "name": name,
        "description": description,
        "model": model,
        "llm": create_base_llm(model),
        "verbose": True,
    } 