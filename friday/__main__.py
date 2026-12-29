"""
FRIDAY -- Main Entry Point & CLI.

This is the heart of FRIDAY. It ties together all subsystems into
a cohesive voice-controlled AI assistant with three modes:

  friday run     -- Full voice mode (mic -> auth -> STT -> brain -> TTS)
  friday text    -- Text-only mode (skip voice, type commands)
  friday enroll  -- Voice enrollment setup
  friday status  -- Show system status
"""

from __future__ import annotations

import sys
import time

import click

from friday.utils.logger import console, get_logger, print_banner

log = get_logger("system")


# ══════════════════════════════════════════════════════════════════════
# CLI GROUP
# ══════════════════════════════════════════════════════════════════════

@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    """FRIDAY — Hybrid AI Assistant"""
    if ctx.invoked_subcommand is None:
        # Default to text mode for easy testing
        ctx.invoke(text_mode)


# ══════════════════════════════════════════════════════════════════════
# VOICE MODE — Full pipeline
# ══════════════════════════════════════════════════════════════════════

@main.command("run")
def voice_mode():
    """Start FRIDAY in full voice mode with biometric authentication."""
    print_banner()

    from friday.audio.listener import AudioListener
    from friday.audio.speaker import AudioSpeaker
    from friday.auth.verifier import VoiceVerifier
    from friday.brain.graph import get_brain
    from friday.config import get_settings
    from friday.stt.transcriber import Transcriber
    from friday.tts.synthesizer import Synthesizer

    settings = get_settings()

    # ── Validate configuration ──
    if not settings.has_llm_key:
        console.print("[bold red]Error: No LLM API key configured![/]")
        console.print("Copy .env.example to .env and add your API key.")
        sys.exit(1)

    # ── Initialize subsystems ──
    console.print("\n[bold]Initializing subsystems...[/]\n")

    listener = AudioListener()
    verifier = VoiceVerifier()
    transcriber = Transcriber()
    brain = get_brain()
    synthesizer = Synthesizer()
    speaker = AudioSpeaker()

    if not verifier.has_voiceprints:
        console.print("[bold yellow]WARNING: No voiceprints enrolled![/]")
        console.print("Run [bold]friday enroll[/] first to set up voice authentication.")
        console.print("Starting in [bold]unauthenticated mode[/] for testing...\n")

    console.print("[bold green]>> FRIDAY is online and listening![/]\n")

    thread_id = f"voice-{int(time.time())}"

    try:
        for utterance in listener.listen():
            # ── Step 1: Biometric Verification ──
            if verifier.has_voiceprints:
                result = verifier.verify(utterance.audio)
                if not result.is_verified:
                    log.warning("Unauthorized voice — ignoring")
                    continue
                log.info(f"Authenticated: {result.speaker_id}")
            else:
                log.debug("Skipping auth (no voiceprints enrolled)")

            # ── Step 2: Transcribe ──
            text = transcriber.transcribe(utterance.audio)
            if not text:
                log.debug("Empty transcription — skipping")
                continue

            console.print(f"\n  [bold cyan]You:[/] {text}")

            # ── Step 3: Process through brain ──
            listener.pause()  # Pause mic while processing

            state = brain.invoke(
                {"user_text": text, "audio_verified": True},
                config={"configurable": {"thread_id": thread_id}},
            )

            response_text = state.get("response_text", "")

            if response_text:
                console.print(f"  [bold green]FRIDAY:[/] {response_text}")

                # ── Step 4: Speak response ──
                audio_bytes = synthesizer.speak(response_text)
                if audio_bytes:
                    speaker.play(audio_bytes, blocking=True)

            listener.resume()  # Resume mic

    except KeyboardInterrupt:
        console.print("\n\n[bold]FRIDAY shutting down...[/]")
    finally:
        listener.stop()
        speaker.stop()


# ══════════════════════════════════════════════════════════════════════
# TEXT MODE — Skip voice, type commands
# ══════════════════════════════════════════════════════════════════════

@main.command("text")
def text_mode():
    """Start FRIDAY in text-only mode (type commands instead of speaking)."""
    print_banner()

    from friday.brain.graph import get_brain
    from friday.config import get_settings
    from friday.tts.synthesizer import Synthesizer

    settings = get_settings()

    if not settings.has_llm_key:
        console.print("[bold red]Error: No LLM API key configured![/]")
        console.print("Copy .env.example to .env and add your API key.")
        sys.exit(1)

    console.print("[bold]Initializing FRIDAY in text mode...[/]\n")

    brain = get_brain()
    synthesizer = Synthesizer()

    thread_id = f"text-{int(time.time())}"

    console.print("[bold green]>> FRIDAY is ready! Type your commands below.[/]")
    console.print("[dim]Type 'exit' or 'quit' to stop. Type 'voice' to switch to voice mode.[/]\n")

    while True:
        try:
            user_input = input("  You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "q"):
                console.print("\n[bold]FRIDAY signing off. Goodbye, Bhavesh![/]")
                break

            if user_input.lower() == "voice":
                console.print("Switching to voice mode...\n")
                voice_mode()
                return

            # Process through brain
            state = brain.invoke(
                {"user_text": user_input, "audio_verified": True},
                config={"configurable": {"thread_id": thread_id}},
            )

            response_text = state.get("response_text", "")

            if response_text:
                console.print(f"  [bold green]FRIDAY:[/] {response_text}\n")

                # Optional: speak the response
                try:
                    synthesizer.speak(response_text)
                except Exception:
                    pass  # TTS is optional in text mode

        except KeyboardInterrupt:
            console.print("\n\n[bold]FRIDAY signing off. Goodbye![/]")
            break
        except Exception as e:
            console.print(f"  [bold red]Error:[/] {e}\n")
            log.error(f"Main loop error: {e}", exc_info=True)


# ══════════════════════════════════════════════════════════════════════
# ENROLLMENT — Voice setup
# ══════════════════════════════════════════════════════════════════════

@main.command("enroll")
@click.option("--speaker-id", default="primary", help="Speaker identifier")
@click.option("--samples", default=5, help="Number of voice samples")
def enroll(speaker_id: str, samples: int):
    """Enroll your voice for biometric authentication."""
    print_banner()

    from friday.auth.enrollment import VoiceEnroller

    enroller = VoiceEnroller(num_samples=samples)
    enroller.enroll(speaker_id=speaker_id)


# ══════════════════════════════════════════════════════════════════════
# STATUS — System check
# ══════════════════════════════════════════════════════════════════════

@main.command("status")
def status():
    """Show FRIDAY system status and configuration."""
    print_banner()

    from friday.auth.enrollment import VoiceEnroller
    from friday.config import get_settings

    settings = get_settings()

    console.print("[bold]System Status[/]\n")

    # LLM
    llm_ok = settings.has_llm_key
    console.print(f"  LLM Provider:    [{'green' if llm_ok else 'red'}]{settings.llm_provider}[/]"
                  f" ({'[OK]' if llm_ok else '[X] missing API key'})")
    console.print(f"  LLM Model:       {settings.resolved_llm_model}")

    # Multi-AI
    ai_count = settings.multi_ai_count
    console.print(f"  Multi-AI:        [{'green' if ai_count > 1 else 'yellow'}]{ai_count} AI providers configured[/]"
                  f" ({'consensus enabled' if ai_count > 1 else 'single-model mode'})")

    # TTS
    tts_ok = settings.has_cartesia
    console.print(f"  TTS Engine:      [{'green' if tts_ok else 'yellow'}]"
                  f"{'Cartesia Sonic 3' if tts_ok else 'pyttsx3 (fallback)'}[/]")

    # Whisper
    console.print(f"  STT Model:       Faster-Whisper ({settings.whisper_model})")
    console.print(f"  Device:          {settings.device}")

    # Safety
    console.print(f"  Safety Mode:     {settings.safety_mode.value}")

    # IoT
    console.print()
    console.print("[bold]  IoT / Smart Home[/]")
    ha_ok = settings.has_home_assistant
    console.print(f"  Home Assistant:  [{'green' if ha_ok else 'dim'}]"
                  f"{'Connected' if ha_ok else 'Not configured'}[/]")
    mqtt_ok = settings.has_mqtt
    console.print(f"  MQTT Broker:     [{'green' if mqtt_ok else 'dim'}]"
                  f"{'Connected' if mqtt_ok else 'Not configured'}[/]")

    # Internet
    console.print(f"  Internet:        [green]Full unrestricted access[/]")

    # Tools
    console.print(f"  SmolAgents:      40 tools loaded (filesystem, internet, IoT, knowledge, NLP, vision, free APIs)")
    console.print(f"  Max Exec Time:   {settings.max_execution_time}s")

    # Voiceprints
    console.print()
    speakers = VoiceEnroller.list_enrolled()
    if speakers:
        console.print(f"  Voiceprints:     [green]{', '.join(speakers)}[/]")
    else:
        console.print(f"  Voiceprints:     [yellow]None enrolled[/]")

    console.print(f"  Auth Threshold:  {settings.auth_threshold}")

    console.print()


# ══════════════════════════════════════════════════════════════════════
# DASHBOARD — Iron Man HUD Web Interface
# ══════════════════════════════════════════════════════════════════════

@main.command("dashboard")
@click.option("--port", default=5000, help="Port for the web server")
@click.option("--host", default="127.0.0.1", help="Host interface to bind to")
@click.option("--no-browser", is_flag=True, default=False, help="Do not automatically open the browser tab")
def dashboard(port: int, host: str, no_browser: bool):
    """Launch the Iron Man-style HUD dashboard in your browser."""
    print_banner()

    from friday.config import get_settings
    settings = get_settings()

    if not settings.has_llm_key:
        console.print("[bold red]Error: No LLM API key configured![/]")
        console.print("Copy .env.example to .env and add your API key.")
        sys.exit(1)

    # Check if FRIDAY dashboard server is already alive on this port
    import urllib.request
    import webbrowser
    probe_url = f"http://127.0.0.1:{port}/api/health"
    try:
        with urllib.request.urlopen(probe_url, timeout=1.5) as resp:
            if resp.status == 200:
                console.print(f"[bold green]>> F.R.I.D.A.Y. daemon is already running on port {port}.[/]")
                if not no_browser:
                    console.print(f"  [bold cyan]Opening HUD: http://127.0.0.1:{port}[/]\n")
                    webbrowser.open(f"http://127.0.0.1:{port}")
                return
    except Exception:
        pass

    console.print(f"[bold]Starting F.R.I.D.A.Y. HUD Dashboard on port {port}...[/]\n")
    console.print(f"  [bold cyan]Open in browser: http://127.0.0.1:{port}[/]\n")
    console.print("[dim]Press Ctrl+C to stop the server.[/]\n")

    if not no_browser:
        webbrowser.open(f"http://127.0.0.1:{port}")

    from friday.server import start_server
    start_server(host=host, port=port)


@main.command("autonomous-cycle")
def autonomous_cycle_cmd():
    """Run a single autonomous self-improvement cycle and exit."""
    import asyncio
    from friday.brain.autonomous import run_single_autonomous_cycle
    from friday.config import get_settings

    print_banner()
    settings = get_settings()

    if not settings.has_llm_key:
        console.print("[bold red]Error: No LLM API key/provider configured![/]")
        console.print("Copy .env.example to .env and configure your model.")
        sys.exit(1)

    console.print("[bold green]>> Launching standalone autonomous upgrade cycle...[/]\n")
    try:
        asyncio.run(run_single_autonomous_cycle())
        console.print("\n[bold green]>> Standalone cycle completed successfully. Exiting.[/]")
    except Exception as e:
        console.print(f"\n[bold red]>> Standalone cycle failed: {e}[/]")
        sys.exit(1)


@main.command("build")
@click.option("--kind", type=click.Choice(["app", "game"]), default="app", help="Project type to synthesize")
@click.option("--name", required=True, help="Project folder slug under projects/")
@click.option("--stack", default="", help="react-vite | html5-app | fastapi-fullstack | html5-canvas | threejs-3d | pygame")
@click.option("--desc", required=True, help="Detailed functional and visual specification")
def cli_build(kind: str, name: str, stack: str, desc: str):
    """Build and live-verify a multi-file App or Playable Game from CLI."""
    print_banner()
    if kind == "game":
        from friday.executor.tools.app_builder import build_game
        report = build_game(name, desc, stack or "html5-canvas", "", True, False)
    else:
        from friday.executor.tools.app_builder import build_web_app
        report = build_web_app(name, desc, stack or "react-vite", "", True, False)
    console.print(report)


@main.command("swarm")
@click.argument("tasks", nargs=-1, required=True)
def cli_swarm(tasks):
    """Dispatch multiple parallel tool-armed Unlimited Subagents from CLI."""
    import json
    from friday.executor.tools.orchestrator import orchestrate_subagent_swarm

    print_banner()
    console.print(orchestrate_subagent_swarm(json.dumps(list(tasks)), True))


@main.command("goal")
@click.option("--name", default="CLI Unlimited Goal", help="Goal label")
@click.option("--verify-cmd", default="", help="Verification command that returns exit code 0 when done")
@click.argument("objective")
def cli_goal(name: str, verify_cmd: str, objective: str):
    """Run an Unlimited self-healing autonomous Goal in the foreground until verified."""
    from friday.executor.tools.orchestrator import launch_unlimited_goal, list_goals
    import json

    print_banner()
    info = json.loads(launch_unlimited_goal(name, objective, verify_cmd, 0))
    gid = info["goal_id"]
    console.print(f"[bold cyan]Goal launched:[/] {gid} ({name})\n")
    try:
        while True:
            all_goals = json.loads(list_goals())
            cur = next((g for g in all_goals if g["goal_id"] == gid), None)
            if cur and cur.get("status") != "running":
                console.print(f"\n[bold green]Goal {gid} finished with status:[/] {cur.get('status')}")
                console.print(cur.get("last_output", ""))
                break
            time.sleep(2.0)
    except KeyboardInterrupt:
        from friday.executor.tools.orchestrator import stop_goal
        console.print(stop_goal(gid))


@main.command("mcp-serve")
def cli_mcp_serve():
    """Serve all FRIDAY tools and resources as a standard stdio JSON-RPC 2.0 MCP Server."""
    from friday.integrations.mcp_server import serve_stdio
    raise SystemExit(serve_stdio())


@main.command("desktop")
@click.option("--port", default=5000, help="Cockpit server port")
def cli_desktop(port: int):
    """Open F.R.I.D.A.Y. in a native frameless Desktop App window (starts daemon if offline)."""
    import urllib.request
    from friday.integrations.ide_bridge import launch_desktop_app

    print_banner()
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.5)
    except Exception:
        console.print(f"[bold yellow]>> Starting F.R.I.D.A.Y. server on port {port}...[/]")
        import subprocess
        from friday.config import PROJECT_ROOT
        subprocess.Popen(
            [sys.executable, "scripts/friday_watchdog.py", "--port", str(port), "--host", "0.0.0.0"],
            cwd=str(PROJECT_ROOT),
        )
        for _ in range(25):
            time.sleep(1)
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.5)
                break
            except Exception:
                pass
    res = launch_desktop_app(port=port, dry_run=False)
    console.print(f"[bold green]>> Desktop App Launched:[/] {res}")


@main.command("ide-connect")
@click.option("--editor", type=click.Choice(["vscode", "cursor", "antigravity", "all"]), default="all")
def cli_ide_connect(editor: str):
    """Write FRIDAY MCP bridge configs for VS Code, Cursor, and external IDEs."""
    from friday.integrations.ide_bridge import connect_editor_configs
    res = connect_editor_configs(target=editor)
    console.print(res)


# ══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    main()
