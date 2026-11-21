"""
FRIDAY Multi-AI Consensus Engine -- The Hive Mind.

Queries multiple AI models in parallel (Claude, GPT-4o, Gemini, DeepSeek,
Llama, Mistral) and synthesizes the best possible answer using a
Critic-based aggregation pattern.

Architecture:
    User Query -> [Claude, GPT-4o, Gemini, DeepSeek, ...] (parallel)
              -> Critic Agent (synthesizes best answer)
              -> Final Response

This makes FRIDAY smarter than any single AI by combining their strengths.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any
import litellm

litellm.drop_params = True

from friday.utils.logger import get_logger

log = get_logger("brain")


@dataclass
class AIResponse:
    """Response from a single AI model."""
    model: str
    content: str
    latency: float           # seconds
    success: bool
    error: str | None = None
    confidence: float = 1.0  # self-rated if available


@dataclass
class ConsensusResult:
    """Final synthesized result from the multi-AI engine."""
    final_answer: str
    individual_responses: list[AIResponse]
    synthesis_model: str
    total_latency: float
    models_queried: int
    models_succeeded: int


# ── Model Registry ──────────────────────────────────────────────────
# All supported AI models with their LiteLLM identifiers
MODEL_REGISTRY = {
    # Cloud APIs
    "claude": {
        "litellm_id": "anthropic/claude-sonnet-4-20250514",
        "key_env": "ANTHROPIC_API_KEY",
        "strengths": "reasoning, analysis, code, safety",
        "tier": "primary",
    },
    "gpt4o": {
        "litellm_id": "openai/gpt-4o",
        "key_env": "OPENAI_API_KEY",
        "strengths": "general knowledge, creativity, vision",
        "tier": "primary",
    },
    "groq_qwen": {
        "litellm_id": "groq/qwen/qwen3.8-27b",
        "key_env": "GROQ_API_KEY",
        "strengths": "speed, open-source coding & uncensored reasoning",
        "tier": "primary",
    },
    "gemini": {
        "litellm_id": "gemini/gemini-3.8-flash",
        "key_env": "GEMINI_API_KEY",
        "strengths": "multimodal, large context, speed",
        "tier": "primary",
    },
    "ollama": {
        "litellm_id": "ollama/dolphin-llama3:8b",
        "key_env": "OLLAMA_ACTIVE",
        "strengths": "uncensored 8B local reasoning for RTX 4050 GPU",
        "tier": "secondary",
    },
}

# ── Synthesis prompt ────────────────────────────────────────────────
SYNTHESIS_PROMPT = """You are the FRIDAY Consensus Engine -- the most advanced AI synthesis system.

You have received responses from {n_models} different AI models to the same question.
Your job is to create the SINGLE BEST possible answer by:

1. Identifying the strongest, most accurate parts of each response
2. Cross-referencing facts between models (if multiple models agree, it's more likely correct)
3. Resolving any contradictions by favoring the most well-reasoned explanation
4. Combining unique insights that only one model provided
5. Producing a clear, comprehensive, definitive answer

IMPORTANT: Your synthesized answer should be BETTER than any individual response.
Do NOT just pick one response -- combine the best of all of them.
Keep it concise and direct since this will be spoken aloud via TTS.

The user's question was: "{question}"

Here are the {n_models} responses:

{responses}

Now provide the SINGLE BEST synthesized answer:"""


class MultiAIEngine:
    """
    Queries multiple AI models in parallel and synthesizes the best answer.

    The engine automatically discovers which API keys are available and
    only queries models that are configured. At minimum, one model must
    be available.
    """

    def __init__(self):
        self._available_models: dict[str, dict] = {}
        self._initialized = False

    def _discover_models(self):
        """Discover which AI models have valid API keys configured."""
        import os

        self._available_models.clear()

        for name, config in MODEL_REGISTRY.items():
            if name.startswith("ollama"):
                # Only register Ollama if the local server is actively running AND the model exists
                try:
                    import urllib.request
                    import json
                    req = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=1.0)
                    data = json.loads(req.read().decode())
                    available_tags = [m.get("name") for m in data.get("models", [])]
                    target_model = config["litellm_id"].replace("ollama/", "")
                    if any(target_model in tag for tag in available_tags) or len(available_tags) > 0:
                        self._available_models[name] = config
                        log.info(f"Multi-AI: {name} available ({config['strengths']})")
                except Exception:
                    pass
                continue

            key_env = config["key_env"]
            key_val = os.environ.get(key_env, "")
            if not key_val and key_env == "GEMINI_API_KEY":
                key_val = os.environ.get("GOOGLE_API_KEY", "")

            if key_val and not key_val.startswith("your-"):
                self._available_models[name] = config
                log.info(f"Multi-AI: {name} available ({config['strengths']})")

        if not self._available_models:
            log.warning("Multi-AI: No models discovered! Check API keys.")
        else:
            log.info(f"Multi-AI: {len(self._available_models)} models available")

        self._initialized = True

    async def _query_model(self, model_name: str, model_config: dict, prompt: str) -> AIResponse:
        """Query a single AI model asynchronously."""
        start = time.time()
        try:
            from litellm import acompletion

            kwargs = {
                "model": model_config["litellm_id"],
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1024,
                "temperature": 0.7,
                "timeout": 15,
            }

            if model_name.startswith("ollama"):
                from friday.config import get_settings
                settings = get_settings()
                kwargs["api_base"] = settings.ollama_url

            response = await acompletion(**kwargs)

            content = response.choices[0].message.content
            latency = time.time() - start

            log.debug(f"  {model_name}: {latency:.1f}s, {len(content)} chars")

            return AIResponse(
                model=model_name,
                content=content,
                latency=latency,
                success=True,
            )

        except Exception as e:
            latency = time.time() - start
            log.warning(f"  {model_name} failed: {e}")
            return AIResponse(
                model=model_name,
                content="",
                latency=latency,
                success=False,
                error=str(e),
            )

    async def _synthesize(self, question: str, responses: list[AIResponse]) -> str:
        """Use the strongest available model to synthesize all responses."""
        successful = [r for r in responses if r.success and r.content]

        if not successful:
            return "I apologize, but I couldn't get a response from any AI model."

        if len(successful) == 1:
            return successful[0].content

        # Format responses for synthesis
        formatted = []
        for i, r in enumerate(successful, 1):
            formatted.append(f"--- Model {i} ({r.model}, {r.latency:.1f}s) ---\n{r.content}")

        responses_text = "\n\n".join(formatted)

        synthesis_prompt = SYNTHESIS_PROMPT.format(
            n_models=len(successful),
            question=question,
            responses=responses_text,
        )

        # Use a successful primary model for synthesis
        synthesis_model = None
        for preferred in ["groq_qwen", "gemini", "claude", "gpt4o"]:
            for r in successful:
                if r.model == preferred and preferred in self._available_models:
                    synthesis_model = self._available_models[preferred]
                    break
            if synthesis_model:
                break

        if not synthesis_model:
            synthesis_model = self._available_models.get(successful[0].model, list(self._available_models.values())[0])

        try:
            from litellm import acompletion

            response = await acompletion(
                model=synthesis_model["litellm_id"],
                messages=[{"role": "user", "content": synthesis_prompt}],
                max_tokens=1024,
                temperature=0.3,
                timeout=10,
            )

            return response.choices[0].message.content

        except Exception as e:
            log.error(f"Synthesis failed: {e}")
            # Fallback: return the longest successful response
            return max(successful, key=lambda r: len(r.content)).content

    async def query_all(self, question: str, use_tiers: str = "all") -> ConsensusResult:
        """
        Query all available AI models and synthesize the best answer.

        Args:
            question: The user's question/prompt.
            use_tiers: "primary" for top models only, "all" for everything.

        Returns:
            ConsensusResult with the synthesized answer and individual responses.
        """
        if not self._initialized:
            self._discover_models()

        # Filter by tier
        models_to_query = {}
        for name, config in self._available_models.items():
            if use_tiers == "all" or config["tier"] == use_tiers:
                models_to_query[name] = config

        if not models_to_query:
            models_to_query = self._available_models

        log.info(f"Multi-AI: Querying {len(models_to_query)} models: {list(models_to_query.keys())}")

        start_total = time.time()

        # Query all models in parallel
        tasks = [
            self._query_model(name, config, question)
            for name, config in models_to_query.items()
        ]
        responses = await asyncio.gather(*tasks)

        # Synthesize
        final_answer = await self._synthesize(question, list(responses))

        total_latency = time.time() - start_total
        succeeded = sum(1 for r in responses if r.success)

        log.info(
            f"Multi-AI: {succeeded}/{len(responses)} models responded, "
            f"synthesized in {total_latency:.1f}s total"
        )

        return ConsensusResult(
            final_answer=final_answer,
            individual_responses=list(responses),
            synthesis_model="consensus",
            total_latency=total_latency,
            models_queried=len(responses),
            models_succeeded=succeeded,
        )

    def query_all_sync(self, question: str, use_tiers: str = "all") -> ConsensusResult:
        """Synchronous wrapper for query_all."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # We're inside an async context, create a new thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, self.query_all(question, use_tiers))
                    return future.result()
            else:
                return loop.run_until_complete(self.query_all(question, use_tiers))
        except RuntimeError:
            return asyncio.run(self.query_all(question, use_tiers))


# ── Singleton ──────────────────────────────────────────────────────
_engine: MultiAIEngine | None = None


def get_multi_ai_engine() -> MultiAIEngine:
    """Get or create the multi-AI consensus engine singleton."""
    global _engine
    if _engine is None:
        _engine = MultiAIEngine()
    return _engine
