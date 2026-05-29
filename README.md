# 🤖 FRIDAY — Hybrid AI Assistant

> Voice-Controlled • Code-Executing • Biometrically Secured

FRIDAY is a powerful hybrid AI assistant that combines **SmolAgents** code execution with **LangGraph** orchestration, secured by **SpeechBrain** biometric voice authentication.

## Architecture

```
🎙️ Microphone → 🔒 SpeechBrain (Voice Auth) → 📝 Faster-Whisper (STT)
    → 🧠 LangGraph (Orchestrator) → 🛡️ Safety Analyzer
    → 🤖 SmolAgents (Code Execution) → 🔊 Cartesia TTS (Voice Output)
```

## Quick Start

### 1. Install Dependencies

```bash
cd friday
python -m venv venv
venv\Scripts\activate        # Windows
pip install -e ".[dev]"
```

### 2. Configure API Keys

```bash
copy .env.example .env
# Edit .env with your API keys
```

### 3. Enroll Your Voice (Optional)

```bash
friday enroll
```

### 4. Run FRIDAY

```bash
# Text mode (easiest to start with)
friday text

# Full voice mode
friday run

# Check system status
friday status
```

## Modes

| Mode | Command | Description |
|:---|:---|:---|
| **Text** | `friday text` | Type commands, no mic needed |
| **Voice** | `friday run` | Full voice pipeline with biometric auth |
| **Enroll** | `friday enroll` | Set up voice authentication |
| **Status** | `friday status` | Check system configuration |

## Safety Modes

| Mode | Behavior |
|:---|:---|
| `strict` | ALL code execution requires approval |
| `moderate` | Only dangerous operations need approval (default) |
| `permissive` | No approval needed (⚠️ dangerous!) |

## Tech Stack

- **SpeechBrain** ECAPA-TDNN — Biometric voice verification
- **Faster-Whisper** — Low-latency speech-to-text
- **LangGraph** — State machine orchestration with human-in-the-loop
- **SmolAgents** — Dynamic Python code generation & execution
- **Cartesia Sonic 3** — Ultra-realistic text-to-speech
- **Claude / GPT-4o** — LLM brain

## License

MIT — Built by Bhavesh Khullar
