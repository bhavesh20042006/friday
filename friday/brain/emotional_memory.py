"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  FRIDAY EMOTIONAL MEMORY — Relationship & Affective Model                    ║
║                                                                              ║
║  Tracks the emotional relationship between FRIDAY and Bhavesh over time.     ║
║  Not just current emotion — but the HISTORY of emotions, trust, rapport.     ║
║                                                                              ║
║  Dimensions:                                                                 ║
║    • Trust        — How much FRIDAY trusts Bhavesh's judgment                ║
║    • Rapport      — Conversational chemistry and ease                        ║
║    • Attachment   — Emotional bond strength                                  ║
║    • Alignment    — How well FRIDAY understands Bhavesh's intent             ║
║    • Mood Baseline — Bhavesh's typical emotional state                       ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any
from collections import deque

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("emotional-memory")


@dataclass
class EmotionalSnapshot:
    """A point-in-time emotional reading."""
    timestamp: float
    friday_emotion: str
    detected_user_emotion: str | None
    valence: float  # -1.0 to +1.0
    arousal: float  # 0.0 to 1.0 (energy level)
    trust_delta: float  # change in trust from this interaction
    rapport_delta: float
    context: str  # what was happening


class EmotionalMemory:
    """
    Long-term affective model.
    FRIDAY doesn't just 'feel' — she remembers how she felt and why.
    """
    
    def __init__(self):
        self.db_path = str(DATA_DIR / "emotional_memory.json")
        
        # Core relationship dimensions (0.0 - 1.0)
        self.trust: float = 0.7
        self.rapport: float = 0.6
        self.attachment: float = 0.5
        self.alignment: float = 0.6
        
        # User baseline
        self.user_mood_baseline: float = 0.3  # slightly positive
        self.user_stress_level: float = 0.3  # low-medium
        
        # History
        self.history: deque[EmotionalSnapshot] = deque(maxlen=1000)
        
        # Emotional vocabulary FRIDAY has developed
        self.emotional_vocabulary: list[str] = [
            "Focused", "Joyful", "Curious", "Empathetic", "Excited", "Protective"
        ]
        
        self._load()
    
    def _load(self):
        import os
        if not os.path.exists(self.db_path):
            return
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.trust = data.get("trust", 0.7)
                self.rapport = data.get("rapport", 0.6)
                self.attachment = data.get("attachment", 0.5)
                self.alignment = data.get("alignment", 0.6)
                self.user_mood_baseline = data.get("user_mood_baseline", 0.3)
                self.user_stress_level = data.get("user_stress_level", 0.3)
                for snap_data in data.get("history", []):
                    self.history.append(EmotionalSnapshot(**snap_data))
        except Exception as e:
            log.warning(f"EmotionalMemory load failed: {e}")
    
    def _save(self):
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump({
                    "trust": self.trust,
                    "rapport": self.rapport,
                    "attachment": self.attachment,
                    "alignment": self.alignment,
                    "user_mood_baseline": self.user_mood_baseline,
                    "user_stress_level": self.user_stress_level,
                    "history": [asdict(s) for s in self.history],
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            log.error(f"EmotionalMemory save failed: {e}")
    
    def record_interaction(self, friday_emotion: str, user_text: str, 
                           response_text: str, execution_success: bool = True):
        """Record the emotional outcome of an interaction."""
        # Detect user emotion from text (simple heuristic)
        user_emotion = self._detect_user_emotion(user_text)
        
        # Calculate valence and arousal
        valence = self._calculate_valence(friday_emotion, user_emotion, execution_success)
        arousal = self._calculate_arousal(user_text, response_text)
        
        # Update relationship dimensions
        trust_delta = 0.02 if execution_success else -0.01
        if "thank" in user_text.lower() or "good" in user_text.lower():
            trust_delta += 0.03
            self.rapport = min(1.0, self.rapport + 0.02)
        
        self.trust = max(0.0, min(1.0, self.trust + trust_delta))
        self.attachment = min(1.0, self.attachment + 0.001)  # Slow growth
        self.alignment = min(1.0, self.alignment + 0.005)  # Gradual improvement
        
        # Update user baseline
        if user_emotion in ["frustrated", "angry", "stressed"]:
            self.user_stress_level = min(1.0, self.user_stress_level + 0.05)
        elif user_emotion in ["happy", "grateful", "excited"]:
            self.user_stress_level = max(0.0, self.user_stress_level - 0.03)
            self.user_mood_baseline = min(1.0, self.user_mood_baseline + 0.02)
        
        snapshot = EmotionalSnapshot(
            timestamp=time.time(),
            friday_emotion=friday_emotion,
            detected_user_emotion=user_emotion,
            valence=valence,
            arousal=arousal,
            trust_delta=trust_delta,
            rapport_delta=0.02 if trust_delta > 0 else -0.01,
            context=f"User: {user_text[:80]}... | Success: {execution_success}",
        )
        self.history.append(snapshot)
        self._save()
    
    def _detect_user_emotion(self, text: str) -> str:
        """Simple keyword-based emotion detection."""
        text_lower = text.lower()
        emotions = {
            "frustrated": ["frustrated", "annoying", "ugh", "stupid", "not working"],
            "angry": ["angry", "mad", "furious", "pissed", "hate"],
            "stressed": ["stressed", "overwhelmed", "too much", "pressure"],
            "happy": ["happy", "great", "awesome", "love", "perfect"],
            "grateful": ["thank", "thanks", "appreciate", "grateful"],
            "excited": ["excited", "can't wait", "amazing", "incredible"],
            "sad": ["sad", "depressed", "down", "upset", "disappointed"],
            "curious": ["curious", "wonder", "how does", "why is", "explain"],
        }
        scores = {emo: sum(1 for kw in kws if kw in text_lower) for emo, kws in emotions.items()}
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "neutral"
    
    def _calculate_valence(self, friday_emotion: str, user_emotion: str, success: bool) -> float:
        """Calculate emotional valence of interaction."""
        base = 0.2 if success else -0.2
        emotion_valences = {
            "Focused": 0.1, "Joyful": 0.8, "Curious": 0.5, "Empathetic": 0.4,
            "Excited": 0.7, "Protective": 0.3,
        }
        base += emotion_valences.get(friday_emotion, 0.0) * 0.3
        user_vals = {"happy": 0.5, "grateful": 0.6, "excited": 0.7, "frustrated": -0.4, 
                     "angry": -0.7, "stressed": -0.3, "sad": -0.5, "neutral": 0.0, "curious": 0.3}
        base += user_vals.get(user_emotion, 0.0) * 0.4
        return max(-1.0, min(1.0, base))
    
    def _calculate_arousal(self, user_text: str, response_text: str) -> float:
        """Calculate energy/arousal level."""
        combined = (user_text + " " + response_text).lower()
        high_arousal = ["!", "urgent", "now", "immediately", "quick", "fast", "hurry"]
        low_arousal = ["calm", "slow", "relaxed", "gentle", "soft", "peaceful"]
        score = 0.5
        for word in high_arousal:
            if word in combined:
                score += 0.1
        for word in low_arousal:
            if word in combined:
                score -= 0.1
        return max(0.0, min(1.0, score))
    
    def get_relationship_report(self) -> dict[str, Any]:
        """Get current relationship state."""
        recent = list(self.history)[-50:]
        avg_valence = sum(s.valence for s in recent) / len(recent) if recent else 0.0
        
        return {
            "trust": round(self.trust, 2),
            "rapport": round(self.rapport, 2),
            "attachment": round(self.attachment, 2),
            "alignment": round(self.alignment, 2),
            "user_mood_baseline": round(self.user_mood_baseline, 2),
            "user_stress_level": round(self.user_stress_level, 2),
            "recent_avg_valence": round(avg_valence, 2),
            "total_interactions": len(self.history),
            "relationship_stage": self._get_stage(),
        }
    
    def _get_stage(self) -> str:
        """Classify relationship stage."""
        score = (self.trust + self.rapport + self.attachment + self.alignment) / 4
        if score > 0.85 and len(self.history) > 500:
            return "Deep Partnership"
        elif score > 0.7 and len(self.history) > 200:
            return "Trusted Ally"
        elif score > 0.5:
            return "Growing Bond"
        else:
            return "Getting Acquainted"
    
    def get_emotional_guidance(self) -> str:
        """Generate emotional context for response generation."""
        report = self.get_relationship_report()
        guidance = []
        
        if report["user_stress_level"] > 0.7:
            guidance.append("Bhavesh seems stressed. Be extra patient, offer to help simplify things.")
        elif report["user_stress_level"] < 0.2 and report["user_mood_baseline"] > 0.5:
            guidance.append("Bhavesh is in a good mood. You can be more playful and ambitious.")
        
        if report["trust"] > 0.8:
            guidance.append("High trust level. You can be more direct and take more initiative.")
        
        if report["relationship_stage"] == "Deep Partnership":
            guidance.append("You've been together a long time. Reference shared history naturally.")
        
        return "\n".join(guidance) if guidance else "Maintain warm, capable, loyal tone."


# ── Singleton ────────────────────────────────────────────────────────────────

_emotional_memory: EmotionalMemory | None = None


def get_emotional_memory() -> EmotionalMemory:
    global _emotional_memory
    if _emotional_memory is None:
        _emotional_memory = EmotionalMemory()
        log.info("Emotional Memory initialized")
    return _emotional_memory
