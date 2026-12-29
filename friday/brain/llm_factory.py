"""
FRIDAY LLM Factory -- Shared LLM instance creation for all brain nodes.

Supports Ollama (local), Google Gemini, Groq, Anthropic, and OpenAI,
with fast cached health checks so offline local daemons immediately fail over
to healthy cloud endpoints instead of stalling user requests.
"""

from __future__ import annotations

import time
import requests

from friday.config import get_settings
from friday.utils.logger import get_logger

log = get_logger("brain")


def extract_text_content(content: object) -> str:
    """Normalize LangChain/Gemini response content (str or content-block list) to text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("content")
                if text:
                    parts.append(str(text))
            else:
                text = getattr(item, "text", None)
                if text:
                    parts.append(str(text))
        return "\n".join(parts).strip()
    return str(content).strip()

# Per-provider safe maximum token limits
_PROVIDER_MAX_TOKENS = {
    "google": 8192,
    "groq": 8192,
    "anthropic": 8192,
    "openai": 8192,
    "ollama": 8192,
}

# Cache Ollama health check briefly to avoid repeated socket timeouts per turn
_OLLAMA_PROBE_CACHE: dict[str, object] = {
    "checked_at": 0.0,
    "online": False,
    "models": [],
}


def probe_ollama_models(base_url: str | None = None, force: bool = False) -> tuple[bool, list[str]]:
    """Fast cached check for local Ollama availability and installed model tags."""
    now = time.time()
    ttl = 20.0 if _OLLAMA_PROBE_CACHE["online"] else 10.0
    if not force and (now - float(_OLLAMA_PROBE_CACHE["checked_at"])) < ttl:
        return bool(_OLLAMA_PROBE_CACHE["online"]), list(_OLLAMA_PROBE_CACHE["models"])  # type: ignore[arg-type]

    url = (base_url or get_settings().ollama_url or "http://localhost:11434").rstrip("/")
    try:
        resp = requests.get(f"{url}/api/tags", timeout=0.5)
        if resp.status_code == 200:
            models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
            _OLLAMA_PROBE_CACHE.update({"checked_at": now, "online": True, "models": models})
            return True, models
    except Exception:
        pass

    _OLLAMA_PROBE_CACHE.update({"checked_at": now, "online": False, "models": []})
    return False, []


def resolve_installed_ollama_model(preferred: str, installed: list[str]) -> str:
    """Resolve an installed Ollama tag (e.g. 'dolphin-llama3' -> 'dolphin-llama3:latest')."""
    if not installed:
        return preferred
    if preferred in installed:
        return preferred
    base = preferred.split(":", 1)[0]
    for tag in installed:
        if tag == base or tag.startswith(f"{base}:"):
            return tag
    return installed[0]


def _pick_healthy_fallback_provider(settings) -> str:
    """Pick the best available configured cloud provider when Ollama is offline."""
    if settings.resolved_google_api_key and not settings.resolved_google_api_key.startswith("your-"):
        return "google"
    if settings.groq_api_key and not settings.groq_api_key.startswith("your-"):
        return "groq"
    if settings.anthropic_api_key and not settings.anthropic_api_key.startswith("your-"):
        return "anthropic"
    if settings.openai_api_key and not settings.openai_api_key.startswith("your-"):
        return "openai"
    return "ollama"


def get_brain_llm(max_tokens: int = 8192, temperature: float = 0.7, requires_vision: bool = False):
    """
    Create a LangChain LLM instance based on the configured provider.
    Falls back immediately to healthy cloud providers if local Ollama is offline.
    """
    settings = get_settings()
    provider = settings.llm_provider

    # --- Ollama Local-First LLM Core ---
    if provider == "ollama":
        online, installed_models = probe_ollama_models(settings.ollama_url)
        if online and installed_models and not requires_vision:
            try:
                from langchain_ollama import ChatOllama
            except ImportError:
                from langchain_community.chat_models import ChatOllama

            resolved_model = resolve_installed_ollama_model(settings.resolved_llm_model, installed_models)
            log.debug(f"Brain LLM: ChatOllama ({resolved_model}) @ {settings.ollama_url}")
            return ChatOllama(
                model=resolved_model,
                base_url=settings.ollama_url,
                temperature=temperature,
                timeout=30.0,
            )

        fallback_provider = _pick_healthy_fallback_provider(settings)
        if fallback_provider != "ollama":
            log.info(f"Ollama unavailable/bypassed for turn; routing primary brain LLM to {fallback_provider}.")
            provider = fallback_provider
        else:
            try:
                from langchain_ollama import ChatOllama
            except ImportError:
                from langchain_community.chat_models import ChatOllama
            return ChatOllama(
                model=settings.resolved_llm_model,
                base_url=settings.ollama_url,
                temperature=temperature,
                timeout=15.0,
            )

    # --- Google Gemini (primary free provider) ---
    if provider == "google" or (not provider):
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = "gemini-2.5-flash"
        safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["google"])
        log.debug(f"Brain LLM: ChatGoogleGenerativeAI ({model}), max_tokens={safe_max}")
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=settings.resolved_google_api_key,
            temperature=temperature,
            max_output_tokens=safe_max,
            timeout=25.0,
            max_retries=1,
        )

    # --- Groq (secondary, fast high-throughput) ---
    if provider == "groq":
        safe_max = min(max_tokens, _PROVIDER_MAX_TOKENS["groq"])
        from langchain_openai import ChatOpenAI
        model_name = settings.llm_model or "qwen/qwen3.8-27b"
        if requires_vision:
            model_name = "llama-3.2-11b-vision-preview"
        return ChatOpenAI(
            model=model_name,
            api_key=settings.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
            max_tokens=safe_max,
            temperature=temperature,
            max_retries=1,
            request_timeout=30.0,
        )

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
