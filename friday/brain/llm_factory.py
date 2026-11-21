"""
FRIDAY LLM Factory -- Shared LLM instance creation for all brain nodes.

Supports Google Gemini (primary, free), Groq, Anthropic, and OpenAI.
Gemini 2.0 Flash is the default - 15 RPM / 1500 RPD on the free tier.
"""

from __future__ import annotations

from friday.config import get_settings
from friday.utils.logger import get_logger

log = get_logger("brain")

# Per-provider safe maximum token limits -- set to maximum capacity for exhaustive, complete answers
_PROVIDER_MAX_TOKENS = {
    "google": 8192,     # Gemini 2.5 Flash supports up to 8192+ output tokens
    "groq": 8192,       # Groq high-capacity models support 8192 output tokens
    "anthropic": 8192,  # Claude 3.5 Sonnet supports 8192 output tokens
    "openai": 8192,     # GPT-4o supports high context
    "ollama": 8192,     # Local Ollama
}


def get_brain_llm(max_tokens: int = 8192, temperature: float = 0.7, requires_vision: bool = False):
    """
    Create a LangChain LLM instance based on the configured provider.
    Token limits are automatically capped to provider maximums.
    """
    settings = get_settings()
    provider = settings.llm_provider

    # --- Ollama Local-First LLM Core ---
    if provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError:
            from langchain_community.chat_models import ChatOllama
            
        log.debug(f"Brain LLM: ChatOllama ({settings.resolved_llm_model}) @ {settings.ollama_url}")
        return ChatOllama(
            model=settings.resolved_llm_model,
            base_url=settings.ollama_url,
            temperature=temperature,
        )

    # --- Google Gemini (primary free provider) ---
    if provider == "google" or (not provider):
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = "gemini-3.8-flash" if not requires_vision else "gemini-3.8-flash"
        safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["google"])
        log.debug(f"Brain LLM: ChatGoogleGenerativeAI ({model}), max_tokens={safe_max}")
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=settings.resolved_google_api_key,
            temperature=temperature,
            max_output_tokens=safe_max,
        )

    # --- Groq (secondary, fast high-throughput) ---
    if provider == "groq":
        safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["groq"])
        from langchain_openai import ChatOpenAI
        model_name = settings.resolved_llm_model or "openai/gpt-oss-120b"
        if requires_vision:
            model_name = "llama-3.2-11b-vision-preview"
        primary_llm = ChatOpenAI(
            model=model_name,
            api_key=settings.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
            max_tokens=safe_max,
            temperature=temperature,
            max_retries=1,
            request_timeout=30.0,
        )
        return primary_llm

    # --- Anthropic Claude ---
    if provider == "anthropic":
        safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["anthropic"])
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=settings.resolved_llm_model,
            api_key=settings.anthropic_api_key,
            max_tokens=safe_max,
            temperature=temperature,
        )

    # --- OpenAI fallback ---
    safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["openai"])
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=settings.resolved_llm_model,
        api_key=settings.openai_api_key,
        max_tokens=safe_max,
        temperature=temperature,
    )
