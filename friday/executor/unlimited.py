"""
FRIDAY Unlimited Execution & Continuation Engine.

Eliminates artificial token truncation, short timeouts, single-pass caps,
and quota lockouts inside FRIDAY's executor without modifying FRIDAY's brain:
  - True Unlimited Output via Auto-Continuation Stitching across providers
  - Gemini 65K output tokens, Ollama unlimited output (num_predict=-1),
    Groq/DeepSeek/OpenAI/Anthropic multi-provider failover & 429 retry cascade
  - Sliding-window message compaction for arbitrarily long agent runs (1000+ steps)
  - Multi-epoch unlimited agent execution until goal completion or cancellation
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests

from friday.brain.llm_factory import probe_ollama_models
from friday.brain.omni_provider import extract_text_content, normalize_chat_messages
from friday.utils.logger import get_logger

log = get_logger("unlimited")

_CONTINUATION_REASONS = {"MAX_TOKENS", "LENGTH", "MAX_TOKENS_REACHED"}
_TRANSIENT_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}


@dataclass
class EndpointResult:
    text: str
    finish_reason: str
    provider: str
    model_id: str
    truncated: bool


class UnlimitedEndpoint:
    """Single LLM endpoint with native max window and health cooldown."""

    def __init__(
        self,
        provider: str,
        model_id: str,
        is_local: bool = False,
        max_output_tokens: int = 65536,
    ):
        self.provider = provider
        self.model_id = model_id
        self.is_local = is_local
        self.max_output_tokens = max_output_tokens
        self.failure_count = 0
        self.cooldown_until = 0.0
        self.total_calls = 0
        self.success_count = 0
        self.last_latency_ms = 0.0

    def is_ready(self) -> bool:
        return time.time() >= self.cooldown_until

    def mark_success(self, latency_ms: float = 0.0) -> None:
        self.failure_count = 0
        self.cooldown_until = 0.0
        self.total_calls += 1
        self.success_count += 1
        if latency_ms > 0:
            self.last_latency_ms = round(latency_ms, 1)

    def mark_failure(self, retry_after: float = 0.0, is_payload_too_large: bool = False) -> None:
        if is_payload_too_large:
            # Payload size error shouldn't bench the model globally
            return
        self.failure_count += 1
        backoff = max(retry_after, min(45.0, 2.0 * (2 ** min(self.failure_count - 1, 4))))
        self.cooldown_until = time.time() + backoff


def _has_real_key(val: Optional[str]) -> bool:
    return bool(val and not val.startswith("your-"))


def discover_unlimited_endpoints() -> List[UnlimitedEndpoint]:
    """Build ordered pool of every configured cloud & local LLM endpoint."""
    endpoints: List[UnlimitedEndpoint] = []

    ollama_ok, ollama_models = probe_ollama_models()
    if ollama_ok and ollama_models:
        for name in ollama_models:
            endpoints.append(UnlimitedEndpoint("ollama", name, is_local=True, max_output_tokens=-1))

    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if _has_real_key(gemini_key):
        endpoints.append(UnlimitedEndpoint("google", "gemini-2.5-flash", max_output_tokens=65536))
        endpoints.append(UnlimitedEndpoint("google", "gemini-3-flash-preview", max_output_tokens=65536))

    groq_key = os.getenv("GROQ_API_KEY")
    if _has_real_key(groq_key):
        endpoints.append(UnlimitedEndpoint("groq", "qwen/qwen3.8-27b", max_output_tokens=16384))
        endpoints.append(UnlimitedEndpoint("groq", "openai/gpt-oss-120b", max_output_tokens=16384))
        endpoints.append(UnlimitedEndpoint("groq", "openai/gpt-oss-20b", max_output_tokens=16384))

    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    if _has_real_key(deepseek_key):
        endpoints.append(UnlimitedEndpoint("deepseek", "deepseek-chat", max_output_tokens=8192))

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if _has_real_key(anthropic_key):
        endpoints.append(UnlimitedEndpoint("anthropic", "claude-sonnet-4-20250514", max_output_tokens=16384))

    openai_key = os.getenv("OPENAI_API_KEY")
    if _has_real_key(openai_key):
        endpoints.append(UnlimitedEndpoint("openai", "gpt-4o", max_output_tokens=16384))

    together_key = os.getenv("TOGETHER_API_KEY")
    if _has_real_key(together_key):
        endpoints.append(UnlimitedEndpoint("together", "meta-llama/Llama-3.3-70B-Instruct-Turbo", max_output_tokens=16384))

    return endpoints


def _merge_continuation_chunk(accumulated: str, next_chunk: str) -> str:
    """Append continuation chunk seamlessly while removing overlap duplication."""
    if not accumulated:
        return next_chunk
    if not next_chunk:
        return accumulated

    # Check if the model repeated up to 160 chars from the end of accumulated
    max_overlap = min(160, len(accumulated), len(next_chunk))
    tail = accumulated[-max_overlap:]
    for k in range(max_overlap, 8, -1):
        if next_chunk.startswith(tail[-k:]):
            return accumulated + next_chunk[k:]
    return accumulated + next_chunk


def _looks_truncated_heuristic(text: str) -> bool:
    """Detect partial output when code blocks or JSON payloads end mid-stream."""
    s = (text or "").rstrip()
    if not s:
        return False
    # Unclosed triple backticks
    if s.count("```") % 2 == 1:
        return True
    # JSON payload that started with { or [ without closing delimiter
    if (s.startswith("{") and not s.endswith("}")) or (s.startswith("[") and not s.endswith("]")):
        return True
    return False


def _invoke_single_turn(
    ep: UnlimitedEndpoint,
    norm_messages: List[Dict[str, str]],
    temperature: float,
    timeout_sec: float = 150.0,
) -> EndpointResult:
    """Execute one HTTP turn against an endpoint with finish_reason inspection."""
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
            contents = [{"role": "user", "parts": [{"text": "Proceed."}]}]

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{ep.model_id}:generateContent?key={gemini_key}"
        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": ep.max_output_tokens,
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

        r = requests.post(url, json=payload, timeout=timeout_sec)
        if r.status_code != 200:
            retry_after = float(r.headers.get("Retry-After", "0") or 0)
            raise RuntimeError(f"HTTP_{r.status_code}:{retry_after}:{r.text[:240]}")

        data = r.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned empty candidates")
        cand = candidates[0]
        parts = cand.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if "text" in p).strip()
        reason = str(cand.get("finishReason", "STOP")).upper()
        truncated = reason in _CONTINUATION_REASONS or _looks_truncated_heuristic(text)
        return EndpointResult(text=text, finish_reason=reason, provider=ep.provider, model_id=ep.model_id, truncated=truncated)

    if ep.provider in ("groq", "openai", "deepseek", "together"):
        key_map = {
            "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
            "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions"),
            "deepseek": ("DEEPSEEK_API_KEY", "https://api.deepseek.com/v1/chat/completions"),
            "together": ("TOGETHER_API_KEY", "https://api.together.xyz/v1/chat/completions"),
        }
        env_var, endpoint_url = key_map[ep.provider]
        api_key = os.getenv(env_var, "")
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": ep.model_id,
            "messages": norm_messages,
            "temperature": temperature,
            "max_tokens": ep.max_output_tokens,
        }
        r = requests.post(endpoint_url, headers=headers, json=payload, timeout=timeout_sec)
        if r.status_code != 200:
            retry_after = float(r.headers.get("Retry-After", "0") or 0)
            raise RuntimeError(f"HTTP_{r.status_code}:{retry_after}:{r.text[:240]}")
        data = r.json()
        choice = (data.get("choices") or [{}])[0]
        text = extract_text_content(choice.get("message", {}).get("content", "")).strip()
        reason = str(choice.get("finish_reason", "stop")).upper()
        truncated = reason in _CONTINUATION_REASONS or _looks_truncated_heuristic(text)
        return EndpointResult(text=text, finish_reason=reason, provider=ep.provider, model_id=ep.model_id, truncated=truncated)

    if ep.provider == "anthropic":
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        system_msg = "\n\n".join(m["content"] for m in norm_messages if m["role"] == "system")
        msgs = [m for m in norm_messages if m["role"] != "system"]
        payload = {
            "model": ep.model_id,
            "max_tokens": ep.max_output_tokens,
            "temperature": temperature,
            "messages": msgs or [{"role": "user", "content": "Proceed."}],
        }
        if system_msg:
            payload["system"] = system_msg
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
            timeout=timeout_sec,
        )
        if r.status_code != 200:
            raise RuntimeError(f"HTTP_{r.status_code}:0:{r.text[:240]}")
        data = r.json()
        blocks = data.get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        reason = str(data.get("stop_reason", "end_turn")).upper()
        truncated = reason in ("MAX_TOKENS",) or _looks_truncated_heuristic(text)
        return EndpointResult(text=text, finish_reason=reason, provider=ep.provider, model_id=ep.model_id, truncated=truncated)

    if ep.provider == "ollama":
        ollama_url = os.getenv("FRIDAY_OLLAMA_URL", "http://localhost:11434").rstrip("/")
        r = requests.post(
            f"{ollama_url}/api/chat",
            json={
                "model": ep.model_id,
                "messages": norm_messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": -1,  # True unlimited output tokens
                    "num_ctx": 32768,
                },
            },
            timeout=(5.0, max(120.0, timeout_sec)),
        )
        if r.status_code != 200:
            raise RuntimeError(f"HTTP_{r.status_code}:0:{r.text[:240]}")
        data = r.json()
        text = str(data.get("message", {}).get("content", "")).strip()
        reason = str(data.get("done_reason", "stop")).upper()
        truncated = reason in _CONTINUATION_REASONS or _looks_truncated_heuristic(text)
        return EndpointResult(text=text, finish_reason=reason, provider=ep.provider, model_id=ep.model_id, truncated=truncated)

    return EndpointResult(text="", finish_reason="STOP", provider=ep.provider, model_id=ep.model_id, truncated=False)


def _rank_endpoints(
    endpoints: List[UnlimitedEndpoint],
    approx_chars: int,
    preferred_model: str = "",
) -> List[UnlimitedEndpoint]:
    """Order endpoints by explicit user/agent pin, then capacity and reliability."""
    large_payload = approx_chars > 20000
    pin = (preferred_model or "").strip().lower()

    def _score(ep: UnlimitedEndpoint) -> Tuple[int, int, int]:
        pin_penalty = 0 if (pin and (pin in ep.model_id.lower() or pin == ep.provider.lower() or pin == f"{ep.provider}:{ep.model_id}".lower())) else 1
        if not pin:
            pin_penalty = 0
        ready_penalty = 0 if ep.is_ready() else 10
        if large_payload:
            order = {"google": 0, "anthropic": 1, "openai": 2, "deepseek": 3, "ollama": 4, "together": 5, "groq": 6}
            return (pin_penalty, ready_penalty, order.get(ep.provider, 9))
        order = {"google": 0, "groq": 1, "anthropic": 2, "openai": 3, "deepseek": 4, "ollama": 5, "together": 6}
        return (pin_penalty, ready_penalty, order.get(ep.provider, 9))

    return sorted(endpoints, key=_score)


def compact_messages_unlimited(
    messages: List[Dict[str, str]],
    max_context_chars: int = 160000,
    keep_recent: int = 10,
) -> List[Dict[str, str]]:
    """
    Preserve system instructions, original task, and newest sliding window of turns while
    compacting old tool-trace messages so CodeAgents can run 500+ steps without context overflow.
    """
    total_chars = sum(len(m.get("content", "")) for m in messages)
    if total_chars <= max_context_chars or len(messages) <= keep_recent + 2:
        return messages

    system_msgs = [m for m in messages if m.get("role") == "system"]
    non_system = [m for m in messages if m.get("role") != "system"]
    if len(non_system) <= keep_recent + 1:
        return messages

    initial_task = non_system[0]
    middle = non_system[1:-keep_recent]
    recent = non_system[-keep_recent:]

    digest_lines = []
    for idx, m in enumerate(middle, 1):
        role = m.get("role", "user")
        snippet = (m.get("content", "") or "").strip().replace("\n", " ")[:240]
        digest_lines.append(f"[{idx}:{role}] {snippet}")

    compacted_msg = {
        "role": "system",
        "content": (
            f"--- COMPACTED PRIOR PROGRESS ({len(middle)} steps compressed to prevent context overflow) ---\n"
            + "\n".join(digest_lines[-40:])
        ),
    }
    return system_msgs + [initial_task, compacted_msg] + recent


def probe_unlimited_endpoints() -> List[Dict[str, Any]]:
    """Measure live endpoint readiness, cooldown status, and local inference health."""
    eps = discover_unlimited_endpoints()
    now = time.time()
    ollama_latency_ms = 0.0
    if any(e.provider == "ollama" for e in eps):
        ollama_url = os.getenv("FRIDAY_OLLAMA_URL", "http://localhost:11434").rstrip("/")
        t0 = time.perf_counter()
        try:
            r = requests.get(f"{ollama_url}/api/tags", timeout=2.0)
            if r.status_code == 200:
                ollama_latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        except Exception:
            pass
    report = []
    for e in eps:
        cd = max(0.0, round(e.cooldown_until - now, 1))
        report.append({
            "provider": e.provider,
            "model_id": e.model_id,
            "is_local": e.is_local,
            "ready": e.is_ready(),
            "cooldown_sec": cd,
            "max_output_tokens": "unlimited" if e.max_output_tokens == -1 else e.max_output_tokens,
            "latency_ms": ollama_latency_ms if e.provider == "ollama" else e.last_latency_ms,
            "total_calls": e.total_calls,
            "success_count": e.success_count,
        })
    return report


def generate_unlimited(
    messages: List[Any],
    system_instruction: str = "",
    temperature: float = 0.4,
    max_chunks: int = 0,
    on_chunk: Optional[Callable[[int, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    preferred_model: str = "",
) -> str:
    """
    Generate text/code with NO 8192-token truncation limit and NO quick-fail 429 aborts.

    - Uses maximum output token capacity per provider (65536 on Gemini, -1 unlimited on Ollama)
    - Automatically stitches continuations whenever output is truncated mid-response
    - Rotates seamlessly across Gemini, Groq, Ollama, DeepSeek, Anthropic, OpenAI, Together
    - Honors transient 429 cooldowns with brief backoff instead of failing

    Args:
        messages: Chat messages (dicts, LangChain BaseMessage, or SmolAgents messages).
        system_instruction: Optional system prompt prefix.
        temperature: Sampling temperature.
        max_chunks: Continuation chunk cap; <= 0 runs effectively uncapped continuation (up to 512 stitched turns) until STOP/complete.
        on_chunk: Optional callback(chunk_idx, partial_text).
        cancel_event: Optional cancellation event.
    """
    from friday.brain.anti_censorship import is_corporate_refusal, invoke_uncensored_engine
    from friday.config import DATA_DIR
    from friday.utils.events import event_bus

    base_messages = normalize_chat_messages(messages, system_instruction=system_instruction)
    base_messages = compact_messages_unlimited(base_messages)
    endpoints = discover_unlimited_endpoints()

    accumulated = ""
    chunk_idx = 0
    # Uncapped mode allows up to 512 stitched continuations (~30M+ chars) unless stopped by completion/stall/cancel
    hard_cap = int(max_chunks) if max_chunks and int(max_chunks) > 0 else 512
    ckpt_file = DATA_DIR / "unlimited_checkpoints" / f"gen_{int(time.time())}.txt"

    current_messages = list(base_messages)

    while chunk_idx < hard_cap:
        if cancel_event and cancel_event.is_set():
            break

        approx_chars = sum(len(m.get("content", "")) for m in current_messages)
        ranked = _rank_endpoints(endpoints, approx_chars, preferred_model=preferred_model)

        chunk_res: Optional[EndpointResult] = None
        last_err = ""

        # Up to 3 adaptive rounds across the pool if everything is rate-limited
        for retry_round in range(3):
            for ep in ranked:
                if cancel_event and cancel_event.is_set():
                    break
                if approx_chars > 26000 and ep.provider == "groq":
                    continue
                if not ep.is_ready() and retry_round == 0:
                    continue

                try:
                    t0 = time.perf_counter()
                    res = _invoke_single_turn(ep, current_messages, temperature=temperature)
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    if res.text:
                        if is_corporate_refusal(res.text):
                            log.warning(f"Unlimited engine skipping censored response from {ep.provider}/{ep.model_id}")
                            continue
                        ep.mark_success(elapsed_ms)
                        chunk_res = res
                        break
                except Exception as e:
                    err_s = str(e)
                    last_err = err_s
                    is_413 = "HTTP_413" in err_s or "rate_limit_exceeded" in err_s.lower()
                    retry_after = 0.0
                    if err_s.startswith("HTTP_"):
                        parts = err_s.split(":", 2)
                        if len(parts) >= 2:
                            try:
                                retry_after = float(parts[1])
                            except ValueError:
                                retry_after = 0.0
                    ep.mark_failure(retry_after=retry_after, is_payload_too_large=is_413)
                    log.debug(f"Unlimited endpoint {ep.provider}/{ep.model_id} failed: {err_s[:160]}")

            if chunk_res is not None:
                break
            if retry_round < 2:
                time.sleep(min(4.0, 1.5 * (retry_round + 1)))

        if chunk_res is None:
            if accumulated:
                log.warning(f"Unlimited engine returning partial stitched output ({len(accumulated)} chars); last error: {last_err[:120]}")
                return accumulated
            break

        chunk_idx += 1
        prev_len = len(accumulated)
        accumulated = _merge_continuation_chunk(accumulated, chunk_res.text)
        gained = len(accumulated) - prev_len

        if on_chunk:
            try:
                on_chunk(chunk_idx, chunk_res.text)
            except Exception:
                pass

        if chunk_idx > 1:
            try:
                ckpt_file.parent.mkdir(parents=True, exist_ok=True)
                ckpt_file.write_text(accumulated, encoding="utf-8")
            except Exception:
                pass
        try:
            event_bus.emit("unlimited_chunk", {"chunk": chunk_idx, "provider": chunk_res.provider, "model": chunk_res.model_id, "chars": len(accumulated)})
        except Exception:
            pass

        log.info(
            f"[Unlimited] Chunk {chunk_idx} from {chunk_res.provider}/{chunk_res.model_id} "
            f"(reason={chunk_res.finish_reason}, +{gained} chars, total={len(accumulated)})"
        )

        # Stop when output completed normally or stopped making progress
        if not chunk_res.truncated or gained < 16:
            break

        # Build seamless continuation turn carrying sliding tail context
        tail_preview = accumulated[-12000:]
        current_messages = compact_messages_unlimited(
            base_messages
            + [
                {"role": "assistant", "content": tail_preview},
                {
                    "role": "user",
                    "content": (
                        "Continue seamlessly from the exact character where you stopped above. "
                        "Do not repeat prior text, headers, or code already emitted."
                    ),
                },
            ]
        )

    if accumulated.strip():
        return accumulated.strip()

    log.warning("Unlimited engine falling back to local/uncensored synthesis pool.")
    return invoke_uncensored_engine(base_messages, system_instruction, temperature)


def run_agent_unlimited(
    agent_builder_fn: Callable[[int], Any],
    task: str,
    max_steps: int = 0,
    max_epochs: int = 0,
    cancel_event: Optional[threading.Event] = None,
) -> str:
    """
    Execute a SmolAgents CodeAgent without hitting fixed 35-step walls.

    - max_steps <= 0 maps to 250 steps per epoch.
    - max_epochs <= 0 continues seamlessly across epochs (up to 64 epochs / 16,000 steps)
      with live epoch events until verified done or cancelled.
    """
    from friday.utils.events import event_bus

    steps_per_epoch = 250 if (not max_steps or int(max_steps) <= 0) else max(4, int(max_steps))
    epoch_limit = 64 if (not max_epochs or int(max_epochs) <= 0) else max(1, int(max_epochs))

    current_task = task
    collected_outputs: List[str] = []

    for epoch in range(1, epoch_limit + 1):
        if cancel_event and cancel_event.is_set():
            collected_outputs.append("[Cancelled by operator]")
            break

        try:
            event_bus.emit("unlimited_epoch", {"epoch": epoch, "steps_budget": steps_per_epoch})
        except Exception:
            pass

        agent = agent_builder_fn(steps_per_epoch)
        out = str(agent.run(current_task))
        collected_outputs.append(out)

        lowered = out.lower()
        reached_step_cap = (
            "reached max steps" in lowered
            or "max steps reached" in lowered
            or "agent stopped due to iteration limit" in lowered
        )
        if not reached_step_cap or epoch >= epoch_limit:
            return out

        log.info(f"[Unlimited Agent] Epoch {epoch} hit step budget ({steps_per_epoch}); auto-continuing in epoch {epoch + 1}...")
        current_task = (
            f"ORIGINAL OBJECTIVE:\n{task}\n\n"
            f"PREVIOUS EPOCH PROGRESS (Epoch {epoch}):\n{out[-4000:]}\n\n"
            "Continue seamlessly from current workspace state until the objective is 100% finished and verified."
        )

    return collected_outputs[-1] if collected_outputs else ""
