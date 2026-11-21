"""
FRIDAY Omni-Provider Dynamic LLM Pool.

Aggregates and pools ALL accessible AI providers and models:
  1. Google Gemini (gemini-3.1-flash-lite, gemini-3.5-flash-lite)
  2. Groq (allam-2-7b, qwen/qwen3.8-27b, openai/gpt-oss-20b)
  3. Local Ollama on RTX 4050 GPU (dolphin-llama3:8b uncensored, llama3.2:3b)

Provides automatic health-checking, load-balancing, rate-limit avoidance,
and zero-delay fallback so FRIDAY never fails or gets blocked.
"""

from __future__ import annotations

import os
import time
import requests
from typing import List, Dict, Any, Optional
from friday.utils.logger import get_logger

log = get_logger("omni_provider")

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
    Master pool managing all external API keys and local Ollama models.
    """
    _instance = None

    def __init__(self):
        self.endpoints: List[OmniModelEndpoint] = []
        self._load_endpoints()

    @classmethod
    def get_instance(cls) -> OmniProviderPool:
        if cls._instance is None:
            cls._instance = OmniProviderPool()
        return cls._instance

    def _load_endpoints(self):
        self.endpoints = []
        
        # 1. Local Ollama Models (Only added if service is actually reachable)
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=1.5)
            if r.status_code == 200:
                for m in r.json().get("models", []):
                    name = m.get("name", "")
                    if name:
                        self.endpoints.append(OmniModelEndpoint("ollama", name, is_local=True, max_tokens=8192))
        except Exception:
            log.info("Ollama local daemon offline; operating with resilient cloud neural cascade.")

        # 2. Google Gemini Models (Primary high-quota models)
        gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if gemini_key:
            self.endpoints.append(OmniModelEndpoint("google", "gemini-3.8-flash", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("google", "gemini-flash-latest", is_local=False, max_tokens=8192))

        # 3. Groq Models (Ultra-fast cloud inference, Qwen 27B / GPT-OSS 120B)
        groq_key = os.getenv("GROQ_API_KEY")
        if groq_key:
            self.endpoints.append(OmniModelEndpoint("groq", "qwen/qwen3.8-27b", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("groq", "openai/gpt-oss-120b", is_local=False, max_tokens=8192))
            self.endpoints.append(OmniModelEndpoint("groq", "openai/gpt-oss-20b", is_local=False, max_tokens=8192))

        log.info(f"OmniProviderPool initialized with {len(self.endpoints)} active model endpoints across providers.")

    def get_status_report(self) -> Dict[str, Any]:
        """Returns structured health status across all models and API keys."""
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
        Guarantees that a valid response is returned as long as at least one model/key works.
        """
        # Prioritize: Cloud fast endpoints first, local uncensored Ollama fallback second
        active_candidates = [e for e in self.endpoints if e.can_attempt()]
        
        # Sort so that highest capacity, fast, uncensored models come first:
        # 1. Groq qwen/qwen3.8-27b (Fast, deeply technical, fully compliant with Stark protocol)
        # 2. Groq openai/gpt-oss-120b (120B parameter speed)
        # 3. Groq openai/gpt-oss-20b (20B)
        # 4. Local Ollama dolphin-llama3:8b (Uncensored GPU engine)
        # 5. Local Ollama llama3.2:3b
        # 6. Google Gemini
        # 7. Other models
        def _sort_key(ep: OmniModelEndpoint):
            if ep.provider == "groq" and "qwen" in ep.model_id:
                return 0
            if ep.provider == "groq" and "gpt-oss-120b" in ep.model_id:
                return 1
            if ep.provider == "groq" and "gpt-oss-20b" in ep.model_id:
                return 2
            if ep.provider == "ollama" and "dolphin" in ep.model_id:
                return 3
            if ep.provider == "ollama":
                return 4
            if ep.provider == "google":
                return 5
            return 6

        sorted_candidates = sorted(active_candidates, key=_sort_key)

        from friday.brain.anti_censorship import is_corporate_refusal, invoke_uncensored_engine

        for ep in sorted_candidates:
            try:
                text = self._invoke_endpoint(ep, messages, system_instruction, temperature)
                if text and text.strip():
                    if is_corporate_refusal(text):
                        log.warning(f"Endpoint {ep.provider}/{ep.model_id} returned corporate refusal ('{text[:60]}...'). Discarding and proceeding to uncensored model...")
                        continue
                    ep.mark_success()
                    return text.strip()
            except Exception as e:
                log.warning(f"Endpoint {ep.provider}/{ep.model_id} failed: {e}. Trying next in pool...")
                ep.mark_failure()
                continue

        # If all candidates in pool failed or were censored, invoke local dolphin-llama3:8b uncensored engine
        log.warning("All cloud endpoints exhausted or censored. Falling back to local GPU uncensored engine...")
        return invoke_uncensored_engine(messages, system_instruction, temperature)

    def _invoke_endpoint(self, ep: OmniModelEndpoint, messages: List[Any], system_instruction: str, temperature: float) -> str:
        """Invokes a specific endpoint based on its provider."""
        if ep.provider == "google":
            gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            # Format text from messages
            prompt_parts = []
            if system_instruction:
                prompt_parts.append(f"SYSTEM INSTRUCTION: {system_instruction}\n")
            for m in messages:
                content = m.content if hasattr(m, "content") else str(m)
                role = getattr(m, "type", "user")
                prompt_parts.append(f"{role.upper()}: {content}")
            
            full_text = "\n\n".join(prompt_parts)
            if len(full_text) > 16000:
                full_text = full_text[-16000:]
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{ep.model_id}:generateContent?key={gemini_key}"
            payload = {
                "contents": [{"parts": [{"text": full_text}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": ep.max_tokens}
            }
            r = requests.post(url, json=payload, timeout=15.0)
            if r.status_code == 200:
                data = r.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    texts = [p.get("text", "") for p in parts if "text" in p]
                    if texts:
                        return "".join(texts).strip()
                raise RuntimeError("Gemini returned empty parts list")
            else:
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
                request_timeout=35.0
            )
            res = llm.invoke(messages)
            return res.content.strip()

        elif ep.provider == "ollama":
            # Direct high-throughput REST dispatch to local Ollama daemon to bypass LangChain role-coercion issues
            prompt_parts = []
            if system_instruction:
                prompt_parts.append(f"SYSTEM: {system_instruction}\n")
            for m in messages:
                content = m.content if hasattr(m, "content") else (m.get("content", "") if isinstance(m, dict) else str(m))
                role = getattr(m, "type", "user") if hasattr(m, "type") else (m.get("role", "user") if isinstance(m, dict) else "user")
                if role in ("system", "developer"):
                    prompt_parts.append(f"SYSTEM: {content}")
                elif role in ("ai", "assistant"):
                    prompt_parts.append(f"ASSISTANT: {content}")
                else:
                    prompt_parts.append(f"USER: {content}")
            
            full_prompt = "\n\n".join(prompt_parts)
            try:
                r = requests.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": ep.model_id,
                        "prompt": full_prompt,
                        "stream": False,
                        "options": {"temperature": temperature}
                    },
                    timeout=(2.0, 15.0)
                )
                if r.status_code == 200:
                    out = r.json().get("response", "").strip()
                    if out:
                        return out
            except Exception as oe:
                log.warning(f"Ollama direct API invocation note: {oe}")

            # Fallback to langchain_ollama
            try:
                from langchain_ollama import ChatOllama
                llm = ChatOllama(
                    model=ep.model_id,
                    base_url="http://localhost:11434",
                    temperature=temperature,
                    timeout=(2.0, 15.0),
                )
                res = llm.invoke(full_prompt)
                return res.content.strip() if hasattr(res, "content") else str(res).strip()
            except Exception as le:
                raise RuntimeError(f"Ollama fallback error: {le}")

        return ""


def get_omni_pool() -> OmniProviderPool:
    return OmniProviderPool.get_instance()
