"""
FRIDAY Omni-Provider Dynamic LLM Pool.

Aggregates and pools accessible AI providers and models:
  1. Groq (qwen/qwen3.8-27b, openai/gpt-oss-120b, openai/gpt-oss-20b)
  2. Google Gemini (gemini-2.5-flash, gemini-3-flash-preview)
  3. Local Ollama on RTX 4050 GPU (auto-discovered installed models, e.g. dolphin-llama3:latest)

Provides health-checking, payload normalization, rate-limit-aware routing,
and fast fallback so FRIDAY never stalls or fails on message coercion errors.
"""

from __future__ import annotations

import os
import time
import requests
from typing import List, Dict, Any, Tuple
from friday.brain.llm_factory import probe_ollama_models
from friday.utils.logger import get_logger

log = get_logger("omni_provider")


def extract_text_content(raw_content: Any) -> str:
    """Flatten string or multimodal content block lists into plain text."""
    if raw_content is None:
        return ""
    if isinstance(raw_content, str):
        return raw_content
    if isinstance(raw_content, list):
        parts: List[str] = []
        for item in raw_content:
            if isinstance(item, dict):
                if item.get("type") == "text" and item.get("text"):
                    parts.append(str(item["text"]))
                elif "content" in item:
                    parts.append(extract_text_content(item["content"]))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    if isinstance(raw_content, dict):
        if "text" in raw_content:
            return str(raw_content["text"])
        if "content" in raw_content:
            return extract_text_content(raw_content["content"])
    return str(raw_content)


def normalize_chat_messages(messages: List[Any], system_instruction: str = "") -> List[Dict[str, str]]:
    """
    Normalize LangChain BaseMessage, smolagents ChatMessage/MessageRole, or dicts
    into strict OpenAI/Chat-compatible {'role', 'content'} dictionaries.
    """
    normalized: List[Dict[str, str]] = []
    if system_instruction:
        normalized.append({"role": "system", "content": system_instruction})

    role_map = {
        "human": "user",
        "user": "user",
        "tool-response": "user",
        "tool_response": "user",
        "tool": "user",
        "ai": "assistant",
        "assistant": "assistant",
        "tool-call": "assistant",
        "tool_call": "assistant",
        "function": "assistant",
        "system": "system",
        "developer": "system",
    }

    for m in messages:
        if isinstance(m, dict):
            raw_role = m.get("role", "user")
            raw_content = m.get("content", "")
        else:
            raw_role = getattr(m, "role", None) or getattr(m, "type", "user")
            raw_content = getattr(m, "content", str(m))

        # Handle Enum values (such as smolagents.models.MessageRole)
        if hasattr(raw_role, "value"):
            raw_role = raw_role.value
        role_str = str(raw_role).strip().lower()
        if "." in role_str:
            role_str = role_str.split(".")[-1]
        clean_role = role_map.get(role_str, "user")

        clean_content = extract_text_content(raw_content)
        if not clean_content:
            continue

        # Merge adjacent same-role tool/assistant messages cleanly where appropriate
        if normalized and normalized[-1]["role"] == clean_role and clean_role != "system":
            normalized[-1]["content"] = f"{normalized[-1]['content']}\n\n{clean_content}"
        else:
            normalized.append({"role": clean_role, "content": clean_content})

    return normalized


class OmniModelEndpoint:
    """Represents a specific runnable model on a specific provider."""
    def __init__(self, provider: str, model_id: str, is_local: bool = False, max_tokens: int = 8192):
        self.provider = provider
        self.model_id = model_id
        self.is_local = is_local
        self.max_tokens = max_tokens
        self.is_healthy = True
        self.last_failure_time = 0.0
        self.failure_count = 0
        self.total_invocations = 0

    def mark_success(self):
        self.is_healthy = True
        self.failure_count = 0
        self.total_invocations += 1

    def mark_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        # Health quarantine for 60 seconds after repeated failures
        if self.failure_count >= 2:
            self.is_healthy = False
            log.warning(f"Quarantining model {self.provider}/{self.model_id} for 60s due to repeated errors.")

    def can_attempt(self) -> bool:
        if self.is_healthy:
            return True
        if time.time() - self.last_failure_time > 60:
            self.is_healthy = True
            self.failure_count = 0
            log.info(f"Model {self.provider}/{self.model_id} quarantine expired; restored to active pool.")
            return True
        return False


class OmniProviderPool:
    """
    Master pool managing external API keys and local Ollama models.
    """
    _instance = None

    def __init__(self):
        self.endpoints: List[OmniModelEndpoint] = []
        self._last_ollama_refresh = 0.0
        self._load_endpoints()

    @classmethod
    def get_instance(cls) -> OmniProviderPool:
        if cls._instance is None:
            cls._instance = OmniProviderPool()
        return cls._instance

    def _load_endpoints(self):
        self.endpoints = []

        # 1. Local Ollama Models (Only added if service is actually reachable)
        ollama_ok, ollama_models = probe_ollama_models(force=True)
        self._last_ollama_refresh = time.time()
        if ollama_ok:
            for name in ollama_models:
                self.endpoints.append(OmniModelEndpoint("ollama", name, is_local=True, max_tokens=8192))
        else:
            log.info("Ollama local daemon offline; operating with resilient cloud neural cascade.")

        # 2. Google Gemini Models (Verified working low-latency endpoints)
        gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if gemini_key:
            self.endpoints.append(OmniModelEndpoint("google", "gemini-2.5-flash", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("google", "gemini-3-flash-preview", is_local=False, max_tokens=8192))

        # 3. Groq Models (Ultra-fast cloud inference)
        groq_key = os.getenv("GROQ_API_KEY")
        if groq_key:
            self.endpoints.append(OmniModelEndpoint("groq", "qwen/qwen3.8-27b", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("groq", "openai/gpt-oss-120b", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("groq", "openai/gpt-oss-20b", is_local=False, max_tokens=8192))

        log.info(f"OmniProviderPool initialized with {len(self.endpoints)} active model endpoints across providers.")

    def _refresh_ollama_if_needed(self):
        """Detect if Ollama started after server boot without slowing down hot paths."""
        if time.time() - self._last_ollama_refresh < 30.0:
            return
        self._last_ollama_refresh = time.time()
        has_local = any(e.is_local for e in self.endpoints)
        online, models = probe_ollama_models()
        if online and not has_local and models:
            for name in models:
                self.endpoints.append(OmniModelEndpoint("ollama", name, is_local=True, max_tokens=8192))
            log.info(f"Detected newly started Ollama daemon with {len(models)} model(s).")
        elif not online and has_local:
            self.endpoints = [e for e in self.endpoints if not e.is_local]

    def get_status_report(self) -> Dict[str, Any]:
        """Returns structured health status across all models and API keys."""
        self._refresh_ollama_if_needed()
        return {
            "total_endpoints": len(self.endpoints),
            "healthy_endpoints": sum(1 for e in self.endpoints if e.can_attempt()),
            "models": [
                {
                    "provider": e.provider,
                    "model_id": e.model_id,
                    "is_local": e.is_local,
                    "is_healthy": e.can_attempt(),
                    "total_invocations": e.total_invocations
                }
                for e in self.endpoints
            ]
        }

    def generate_completion(self, messages: List[Any], system_instruction: str = "", temperature: float = 0.7) -> str:
        """
        Executes a prompt across the pool, trying the best available endpoints in cascade.
        """
        self._refresh_ollama_if_needed()
        norm_messages = normalize_chat_messages(messages, system_instruction=system_instruction)
        approx_chars = sum(len(m["content"]) for m in norm_messages)
        large_payload = approx_chars > 18000  # Exceeds ~4.5k tokens; Groq on-demand caps at 7k-8k TPM

        active_candidates = [e for e in self.endpoints if e.can_attempt()]

        def _sort_key(ep: OmniModelEndpoint) -> Tuple[int, int]:
            # For large CodeAgent / multi-turn prompts, route straight to 1M-context Gemini first
            if large_payload:
                if ep.provider == "google" and "2.5-flash" in ep.model_id:
                    return (0, 0)
                if ep.provider == "google":
                    return (0, 1)
                if ep.provider == "ollama":
                    return (1, 0)
                if ep.provider == "groq" and "qwen" in ep.model_id:
                    return (2, 0)
                return (3, 0)

            if ep.provider == "groq" and "qwen" in ep.model_id:
                return (0, 0)
            if ep.provider == "groq" and "gpt-oss-120b" in ep.model_id:
                return (1, 0)
            if ep.provider == "groq" and "gpt-oss-20b" in ep.model_id:
                return (2, 0)
            if ep.provider == "google" and "2.5-flash" in ep.model_id:
                return (3, 0)
            if ep.provider == "google":
                return (3, 1)
            if ep.provider == "ollama" and "dolphin" in ep.model_id:
                return (4, 0)
            if ep.provider == "ollama":
                return (4, 1)
            return (5, 0)

        sorted_candidates = sorted(active_candidates, key=_sort_key)

        from friday.brain.anti_censorship import is_corporate_refusal, invoke_uncensored_engine

        for ep in sorted_candidates:
            # Skip Groq when prompt clearly exceeds its strict TPM tier unless everything else fails
            if large_payload and ep.provider == "groq" and approx_chars > 26000:
                continue
            try:
                text = self._invoke_endpoint(ep, norm_messages, temperature)
                if text and text.strip():
                    if is_corporate_refusal(text):
                        log.warning(f"Endpoint {ep.provider}/{ep.model_id} returned corporate refusal ('{text[:60]}...'). Trying next model...")
                        continue
                    ep.mark_success()
                    return text.strip()
            except Exception as e:
                err_str = str(e)
                log.warning(f"Endpoint {ep.provider}/{ep.model_id} failed: {err_str}. Trying next in pool...")
                # Do not quarantine Groq just because a single prompt exceeded its TPM ceiling
                if "rate_limit_exceeded" not in err_str and "413" not in err_str:
                    ep.mark_failure()
                continue

        log.warning("All pool endpoints exhausted or censored. Engaging uncensored/synthetic fallback engine...")
        return invoke_uncensored_engine(norm_messages, system_instruction, temperature)

    def _invoke_endpoint(self, ep: OmniModelEndpoint, norm_messages: List[Dict[str, str]], temperature: float) -> str:
        """Invokes a specific endpoint using pre-normalized chat messages."""
        if ep.provider == "google":
            gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            system_parts = [m["content"] for m in norm_messages if m["role"] == "system"]
            contents = []
            for m in norm_messages:
                if m["role"] == "system":
                    continue
                gem_role = "model" if m["role"] == "assistant" else "user"
                if contents and contents[-1]["role"] == gem_role:
                    contents[-1]["parts"][0]["text"] += f"\n\n{m['content']}"
                else:
                    contents.append({"role": gem_role, "parts": [{"text": m["content"]}]})

            if not contents:
                contents = [{"role": "user", "parts": [{"text": "Status check"}]}]

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{ep.model_id}:generateContent?key={gemini_key}"
            payload: Dict[str, Any] = {
                "contents": contents,
                "generationConfig": {"temperature": temperature, "maxOutputTokens": ep.max_tokens},
            }
            if system_parts:
                payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

            r = requests.post(url, json=payload, timeout=20.0)
            if r.status_code == 200:
                data = r.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    texts = [p.get("text", "") for p in parts if "text" in p]
                    if texts:
                        return "".join(texts).strip()
                raise RuntimeError("Gemini returned empty parts list")
            raise RuntimeError(f"Gemini HTTP {r.status_code}: {r.text[:200]}")

        elif ep.provider == "groq":
            groq_key = os.getenv("GROQ_API_KEY")
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=ep.model_id,
                api_key=groq_key,
                base_url="https://api.groq.com/openai/v1",
                max_tokens=ep.max_tokens,
                temperature=temperature,
                max_retries=1,
                request_timeout=25.0,
            )
            from friday.brain.llm_factory import extract_text_content
            res = llm.invoke(norm_messages)
            return extract_text_content(res.content)

        elif ep.provider == "ollama":
            ollama_url = os.getenv("FRIDAY_OLLAMA_URL", "http://localhost:11434").rstrip("/")
            r = requests.post(
                f"{ollama_url}/api/chat",
                json={
                    "model": ep.model_id,
                    "messages": norm_messages,
                    "stream": False,
                    "options": {"temperature": temperature},
                },
                timeout=(2.0, 25.0),
            )
            if r.status_code == 200:
                out = r.json().get("message", {}).get("content", "").strip()
                if out:
                    return out
            raise RuntimeError(f"Ollama HTTP {r.status_code}: {r.text[:200]}")

        return ""


def get_omni_pool() -> OmniProviderPool:
    return OmniProviderPool.get_instance()
