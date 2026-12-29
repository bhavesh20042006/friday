"""
FRIDAY SmolAgents CodeAgent -- LIMITLESS Python code generation & execution.

The most powerful version: 24 tools, expanded imports, IoT control,
full internet access, multi-AI consensus, and no artificial limits.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from typing import Any

from friday.config import get_settings
from friday.utils.logger import get_logger

log = get_logger("exec")

# ── EXPANDED authorized imports -- near limitless ──────────────────
AUTHORIZED_IMPORTS = [
    # Core Python
    "os", "sys", "pathlib", "json", "csv", "datetime", "time", "math",
    "statistics", "collections", "itertools", "functools", "re", "glob",
    "shutil", "subprocess", "platform", "textwrap", "string", "random",
    "hashlib", "base64", "urllib", "http", "socket", "struct", "io",
    "tempfile", "zipfile", "tarfile", "gzip", "copy", "threading",
    "concurrent", "asyncio", "dataclasses", "enum", "typing",
    "uuid", "secrets", "hmac", "decimal", "fractions",
    "logging", "traceback", "inspect", "ast", "tokenize",
    "xml", "html", "email", "mimetypes", "webbrowser",
    "configparser", "argparse", "getpass", "signal",
    "ctypes", "winreg",  # Windows system access
    
    # Phase 3 Enhancements
    "cryptography", "cryptography.fernet",
    "plotly", "plotly.graph_objects",
    "networkx",
    "logging", "traceback", "inspect", "ast", "tokenize",
    "xml", "html", "email", "mimetypes", "webbrowser",
    "configparser", "argparse", "getpass", "signal",
    "ctypes", "winreg",  # Windows system access

    # Data science & ML
    "numpy", "pandas", "scipy", "sklearn",
    "matplotlib", "seaborn", "plotly",

    # Web & networking
    "requests", "httpx", "aiohttp", "websocket",
    "bs4", "lxml", "selenium",

    # Database
    "sqlite3", "pymongo", "redis",

    # IoT & hardware
    "paho", "tinytuya", "serial",

    # AI & ML
    "torch", "transformers", "openai", "anthropic",
    "litellm", "langchain", "smolagents",

    # Image & media
    "PIL", "cv2", "ffmpeg",

    # System automation
    "pyautogui", "pyperclip", "psutil", "schedule",
    "watchdog", "win32api", "win32com",

    # Knowledge & NLP
    "arxiv", "PyPDF2", "textblob", "nltk", "reportlab", "pptx",

    # Advanced ML & NLP
    "sentence_transformers", "sklearn", "sklearn.linear_model",
    "sklearn.cluster", "sklearn.ensemble", "sklearn.feature_extraction",
    "sklearn.metrics",

    # Creative Suite libraries
    "docx", "pyttsx3", "wave", "struct", "google.generativeai",
    "plotly.express", "plotly.graph_objects", "plotly.subplots",
]


class OmniSmolAgentsModel:
    """
    SmolAgents Model implementation backed by FRIDAY's OmniProviderPool.
    Dynamically routes across Google Gemini, Groq, and local Ollama models,
    with optional explicit model pinning.
    """
    def __init__(self, preferred_model: str = "", **kwargs):
        from smolagents import Model
        self.preferred_model = (preferred_model or "").strip()
        self.model_id = self.preferred_model or "omni-pool"
        from friday.brain.omni_provider import get_omni_pool
        self.pool = get_omni_pool()

    def __call__(self, *args, **kwargs):
        return self.generate(*args, **kwargs)

    def generate(
        self,
        messages: list[Any],
        stop_sequences: list[str] | None = None,
        response_format: dict[str, str] | None = None,
        tools_to_call_from: list[Any] | None = None,
        **kwargs,
    ):
        from smolagents.models import ChatMessage, TokenUsage
        from friday.executor.unlimited import generate_unlimited

        # Generate through FRIDAY Unlimited Engine (auto-continuation stitching, 65K/-1 output, 429 rotation)
        resp_text = generate_unlimited(
            messages,
            temperature=0.4,
            max_chunks=0,
            preferred_model=self.preferred_model,
        )

        if stop_sequences:
            for s in stop_sequences:
                if s in resp_text:
                    resp_text = resp_text.split(s)[0]

        return ChatMessage(
            role="assistant",
            content=resp_text,
            token_usage=TokenUsage(
                input_tokens=max(len(str(messages)) // 4, 1),
                output_tokens=max(len(resp_text) // 4, 1),
            )
        )


def _get_llm_model(preferred_model: str = ""):
    """Create the resilient OmniProvider LLM model for SmolAgents."""
    log.info(f"SmolAgents CodeAgent: Initializing OmniSmolAgentsModel (pin={preferred_model or 'auto'})...")
    return OmniSmolAgentsModel(preferred_model=preferred_model)


def _get_curated_core_tools():
    """Curated high-impact tool suite that fits comfortably within Groq's 8,000 TPM limit."""
    from friday.executor.tools.filesystem import (
        read_file, write_file, list_directory, search_files,
        verify_python_syntax, replace_in_file, rename_path
    )
    from friday.executor.tools.engineering import (
        grep_search, read_file_lines, extract_code_outline, multi_edit_file,
        find_symbol_references, run_diagnostics
    )
    from friday.executor.tools.verification import (
        git_workspace_status, git_diff_inspect, git_checkpoint, git_restore_checkpoint,
        run_verification_suite, save_artifact, list_artifacts
    )
    from friday.executor.tools.system import get_system_info, get_clipboard_content
    from friday.executor.tools.shell import run_shell_command
    from friday.executor.tools.internet import (
        advanced_web_search, search_news, scrape_webpage,
        make_api_request, download_file, lookup_wikipedia,
        get_weather, get_current_datetime
    )
    from friday.executor.tools.iot import (
        list_smart_devices, control_light, control_fan,
        control_ac, control_speaker, control_switch
    )
    from friday.executor.tools.memory import remember_fact, recall_facts, search_memory
    from friday.executor.tools.knowledge_graph import query_knowledge_graph
    from friday.executor.tools.world_model_tools import query_world_model, record_world_fact, infer_entity_connections
    from friday.executor.tools.media_generator import design_interactive_webpage
    from friday.executor.tools.creative_suite import (
        generate_ai_image, analyze_and_visualize_data,
        generate_mind_map, draft_professional_document
    )
    from friday.executor.tools.self_improve import write_and_install_new_tool
    from friday.executor.tools.agentic_browser import (
        navigate_and_extract_webpage, browser_interact_and_submit,
        browser_capture_screenshot, audit_live_webpage, verify_interactive_app,
        browser_open_session, browser_session_act, browser_close_session
    )
    from friday.executor.tools.app_builder import (
        build_web_app, build_game, upgrade_project, list_built_projects,
        read_project_files, save_project_file, verify_project_live,
        start_dev_server, stop_dev_server, list_dev_servers
    )
    from friday.executor.tools.orchestrator import (
        orchestrate_subagent_swarm, spawn_subagent, spawn_swarm_batch, monitor_swarm_health,
        message_subagent, switch_subagent_model,
        list_subagents, get_subagent_result, kill_subagent,
        inspect_subagent_workspace_diff, merge_subagent_workspace,
        post_swarm_board, read_swarm_board, run_agent_pipeline, build_project_with_squad,
        launch_unlimited_goal, stop_goal, list_goals
    )
    from friday.executor.tools.skills_workflows import (
        create_project_rule, list_project_rules,
        create_skill, list_skills,
        schedule_automation, list_automations, stop_automation
    )
    from friday.executor.tools.mcp_tools import (
        mcp_list_servers, mcp_add_server, mcp_discover_tools,
        mcp_call_tool, mcp_list_resources, mcp_read_resource
    )
    from friday.executor.hooks import (
        register_lifecycle_hook, list_lifecycle_hooks, remove_lifecycle_hook
    )
    from friday.executor.tools.workflows_dsl import (
        run_workflow_script, list_workflow_runs
    )
    from friday.executor.tools.task_tracker import (
        set_agent_focus, update_task_steps, ask_operator_question
    )
    from friday.plugins.bundles import (
        search_plugin_catalog, install_plugin_bundle, list_plugin_bundles, toggle_plugin_bundle, uninstall_plugin_bundle
    )
    from friday.integrations.ide_bridge import (
        list_ide_integrations, connect_external_ide
    )
    from friday.executor.tools.api_orchestrator import (
        orchestrate_email_action, orchestrate_calendar_event,
        orchestrate_smart_home_scene, orchestrate_digital_life_workflow
    )

    return [
        read_file, read_file_lines, grep_search, extract_code_outline, multi_edit_file,
        find_symbol_references, run_diagnostics,
        write_file, list_directory, search_files, verify_python_syntax, replace_in_file, rename_path,
        git_workspace_status, git_diff_inspect, git_checkpoint, git_restore_checkpoint, run_verification_suite, save_artifact, list_artifacts,
        build_web_app, build_game, upgrade_project, list_built_projects,
        read_project_files, save_project_file, verify_project_live,
        start_dev_server, stop_dev_server, list_dev_servers,
        create_project_rule, list_project_rules, create_skill, list_skills, schedule_automation, list_automations, stop_automation,
        register_lifecycle_hook, list_lifecycle_hooks, remove_lifecycle_hook,
        run_workflow_script, list_workflow_runs,
        set_agent_focus, update_task_steps, ask_operator_question,
        search_plugin_catalog, install_plugin_bundle, list_plugin_bundles, toggle_plugin_bundle, uninstall_plugin_bundle,
        list_ide_integrations, connect_external_ide,
        mcp_list_servers, mcp_add_server, mcp_discover_tools, mcp_call_tool, mcp_list_resources, mcp_read_resource,
        get_system_info, get_clipboard_content, run_shell_command,
        orchestrate_subagent_swarm, spawn_subagent, spawn_swarm_batch, monitor_swarm_health, message_subagent, switch_subagent_model, list_subagents, get_subagent_result, kill_subagent,
        inspect_subagent_workspace_diff, merge_subagent_workspace,
        post_swarm_board, read_swarm_board, run_agent_pipeline, build_project_with_squad, launch_unlimited_goal, stop_goal, list_goals,
        advanced_web_search, search_news, scrape_webpage, make_api_request, download_file, lookup_wikipedia, get_weather, get_current_datetime,
        navigate_and_extract_webpage, browser_interact_and_submit, browser_capture_screenshot, audit_live_webpage, verify_interactive_app,
        browser_open_session, browser_session_act, browser_close_session,
        orchestrate_email_action, orchestrate_calendar_event, orchestrate_smart_home_scene, orchestrate_digital_life_workflow,
        list_smart_devices, control_light, control_fan, control_ac, control_speaker, control_switch,
        remember_fact, recall_facts, search_memory, query_knowledge_graph, query_world_model, record_world_fact, infer_entity_connections,
        design_interactive_webpage, generate_ai_image, analyze_and_visualize_data, generate_mind_map, draft_professional_document,
        write_and_install_new_tool
    ]


def _get_tools():
    """Load FRIDAY tools with context-budget safety for Groq / OmniProvider cascade."""
    settings = get_settings()

    # Use curated core tool suite when on Groq or when Ollama may fall back to Groq
    if settings.llm_provider in ("groq", "ollama"):
        return _get_curated_core_tools()

    tools = []

    # ── Filesystem & Precision Engineering tools ──
    from friday.executor.tools.filesystem import (
        read_file, write_file, list_directory, search_files,
        verify_python_syntax, replace_in_file, rename_path
    )
    from friday.executor.tools.engineering import (
        grep_search, read_file_lines, extract_code_outline, multi_edit_file,
        find_symbol_references, run_diagnostics
    )
    from friday.executor.tools.verification import (
        git_workspace_status, git_diff_inspect, git_checkpoint, git_restore_checkpoint,
        run_verification_suite, save_artifact, list_artifacts
    )
    tools.extend([
        read_file, read_file_lines, grep_search, extract_code_outline, multi_edit_file,
        find_symbol_references, run_diagnostics,
        write_file, list_directory, search_files, verify_python_syntax, replace_in_file, rename_path,
        git_workspace_status, git_diff_inspect, git_checkpoint, git_restore_checkpoint,
        run_verification_suite, save_artifact, list_artifacts
    ])

    # ── System tools ──
    from friday.executor.tools.system import get_system_info, get_clipboard_content
    tools.extend([get_system_info, get_clipboard_content])

    # ── Shell tool ──
    from friday.executor.tools.shell import run_shell_command
    tools.append(run_shell_command)

    # ── Internet tools (FULL access) ──
    from friday.executor.tools.internet import (
        advanced_web_search, search_news, scrape_webpage,
        make_api_request, download_file, lookup_wikipedia,
        get_weather, get_current_datetime, query_multiple_ais,
    )
    tools.extend([
        advanced_web_search, search_news, scrape_webpage,
        make_api_request, download_file, lookup_wikipedia,
        get_weather, get_current_datetime, query_multiple_ais,
    ])

    # ── IoT Smart Home tools ──
    from friday.executor.tools.iot import (
        list_smart_devices, control_light, control_fan,
        control_ac, control_speaker, control_switch,
    )
    tools.extend([
        list_smart_devices, control_light, control_fan,
        control_ac, control_speaker, control_switch,
    ])

    # ── Specialized Knowledge & NLP tools ──
    from friday.executor.tools.knowledge import (
        search_academic_papers, read_pdf_document, analyze_text_nlp,
    )
    tools.extend([search_academic_papers, read_pdf_document, analyze_text_nlp])

    # ── Vision & Hybrid Intelligence tools ──
    from friday.executor.tools.vision import (
        analyze_image_with_gemini, hybrid_intelligence_query,
    )
    tools.extend([analyze_image_with_gemini, hybrid_intelligence_query])

    # ── Free API tools (no keys needed) ──
    from friday.executor.tools.free_apis import (
        get_detailed_weather, get_crypto_prices, get_country_info,
        search_books, get_nasa_picture_of_the_day,
        get_inspirational_quote, get_ip_location,
    )
    tools.extend([
        get_detailed_weather, get_crypto_prices, get_country_info,
        search_books, get_nasa_picture_of_the_day,
        get_inspirational_quote, get_ip_location,
    ])

    # ── Advanced NLP & ML tools ──
    from friday.executor.tools.advanced_nlp import (
        compute_semantic_similarity, find_most_relevant_text,
        predict_with_sklearn, analyze_data_statistics,
        analyze_text_subtext,
    )
    tools.extend([
        compute_semantic_similarity, find_most_relevant_text,
        predict_with_sklearn, analyze_data_statistics,
        analyze_text_subtext,
    ])

    # ── Phase 3: Security, Visualization, GNNs ──
    from friday.executor.tools.security import (
        encrypt_text, decrypt_text, encrypt_file, decrypt_file,
    )
    tools.extend([encrypt_text, decrypt_text, encrypt_file, decrypt_file])

    from friday.executor.tools.visualizer import generate_3d_scatter_plot
    tools.append(generate_3d_scatter_plot)

    from friday.executor.tools.ml_advanced import (
        analyze_graph_network, perform_unsupervised_clustering,
        simulate_q_learning,
    )
    tools.extend([
        analyze_graph_network, perform_unsupervised_clustering, simulate_q_learning
    ])

    # ── Phase 4: Memory, Local Vision, Knowledge Graph ──
    from friday.executor.tools.memory import (
        remember_fact, recall_facts, search_memory,
    )
    tools.extend([remember_fact, recall_facts, search_memory])

    from friday.executor.tools.local_vision import (
        analyze_image_edges, detect_faces,
    )
    tools.extend([analyze_image_edges, detect_faces])

    from friday.executor.tools.knowledge_graph import query_knowledge_graph
    tools.append(query_knowledge_graph)
    
    # ── Phase 5: Financial Intelligence & Backup ──
    from friday.executor.tools.market_intelligence import analyze_stock_trend
    tools.append(analyze_stock_trend)
    
    from friday.executor.tools.backup_manager import backup_system_core
    tools.append(backup_system_core)

    # ── App & Game Studio + Dev Server Manager ──
    from friday.executor.tools.app_builder import (
        build_web_app, build_game, upgrade_project, list_built_projects,
        read_project_files, save_project_file, verify_project_live,
        start_dev_server, stop_dev_server, list_dev_servers
    )
    tools.extend([
        build_web_app, build_game, upgrade_project, list_built_projects,
        read_project_files, save_project_file, verify_project_live,
        start_dev_server, stop_dev_server, list_dev_servers
    ])

    # ── Rules, Skills & Background Automations ──
    from friday.executor.tools.skills_workflows import (
        create_project_rule, list_project_rules,
        create_skill, list_skills,
        schedule_automation, list_automations, stop_automation
    )
    tools.extend([
        create_project_rule, list_project_rules,
        create_skill, list_skills,
        schedule_automation, list_automations, stop_automation
    ])

    # ── Parallel Swarm, Subagents, Goals, Workflows DSL & MCP Runtime ──
    from friday.executor.tools.orchestrator import (
        orchestrate_subagent_swarm, spawn_subagent, spawn_swarm_batch, monitor_swarm_health,
        message_subagent, switch_subagent_model,
        list_subagents, get_subagent_result, kill_subagent,
        inspect_subagent_workspace_diff, merge_subagent_workspace,
        post_swarm_board, read_swarm_board, run_agent_pipeline, build_project_with_squad,
        launch_unlimited_goal, stop_goal, list_goals
    )
    from friday.executor.hooks import (
        register_lifecycle_hook, list_lifecycle_hooks, remove_lifecycle_hook
    )
    from friday.executor.tools.workflows_dsl import (
        run_workflow_script, list_workflow_runs
    )
    from friday.executor.tools.task_tracker import (
        set_agent_focus, update_task_steps, ask_operator_question
    )
    from friday.plugins.bundles import (
        search_plugin_catalog, install_plugin_bundle, list_plugin_bundles, toggle_plugin_bundle, uninstall_plugin_bundle
    )
    from friday.integrations.ide_bridge import (
        list_ide_integrations, connect_external_ide
    )
    from friday.executor.tools.mcp_tools import (
        mcp_list_servers, mcp_add_server, mcp_discover_tools,
        mcp_call_tool, mcp_list_resources, mcp_read_resource
    )
    tools.extend([
        orchestrate_subagent_swarm, spawn_subagent, spawn_swarm_batch, monitor_swarm_health,
        message_subagent, switch_subagent_model,
        list_subagents, get_subagent_result, kill_subagent,
        inspect_subagent_workspace_diff, merge_subagent_workspace,
        post_swarm_board, read_swarm_board, run_agent_pipeline, build_project_with_squad,
        launch_unlimited_goal, stop_goal, list_goals,
        register_lifecycle_hook, list_lifecycle_hooks, remove_lifecycle_hook,
        run_workflow_script, list_workflow_runs,
        set_agent_focus, update_task_steps, ask_operator_question,
        search_plugin_catalog, install_plugin_bundle, list_plugin_bundles, toggle_plugin_bundle, uninstall_plugin_bundle,
        list_ide_integrations, connect_external_ide,
        mcp_list_servers, mcp_add_server, mcp_discover_tools,
        mcp_call_tool, mcp_list_resources, mcp_read_resource,
    ])

    # ── Phase 8: Hardware Interface (pyserial) ──
    from friday.executor.tools.hardware_interface import (
        scan_serial_ports, send_serial_command, read_serial_data
    )
    tools.extend([scan_serial_ports, send_serial_command, read_serial_data])

    # ── Phase 9: Vector Memory & Agentic Browser ──
    try:
        from friday.executor.tools.vector_memory import embed_memory, semantic_search
        tools.extend([embed_memory, semantic_search])
    except ImportError:
        pass
        
    try:
        from friday.executor.tools.agentic_browser import (
            navigate_and_extract_webpage,
            browser_interact_and_submit,
            browser_capture_screenshot,
            audit_live_webpage,
            verify_interactive_app,
            browser_open_session,
            browser_session_act,
            browser_close_session,
        )
        tools.extend([
            navigate_and_extract_webpage,
            browser_interact_and_submit,
            browser_capture_screenshot,
            audit_live_webpage,
            verify_interactive_app,
            browser_open_session,
            browser_session_act,
            browser_close_session,
        ])
    except ImportError:
        pass

    # ── Multi-Media Generation tools ──
    from friday.executor.tools.media_generator import (
        design_interactive_webpage, generate_pdf_document, generate_ppt_presentation
    )
    tools.extend([design_interactive_webpage, generate_pdf_document, generate_ppt_presentation])

    # ── Creative Suite tools (9 AI-inspired capabilities) ──
    from friday.executor.tools.creative_suite import (
        generate_ai_image,
        analyze_and_visualize_data,
        deep_research_report,
        compose_audio_soundscape,
        organize_smart_notes,
        generate_video_storyboard,
        generate_mind_map,
        draft_professional_document,
        narrate_text_to_audio,
    )
    tools.extend([
        generate_ai_image,
        analyze_and_visualize_data,
        deep_research_report,
        compose_audio_soundscape,
        organize_smart_notes,
        generate_video_storyboard,
        generate_mind_map,
        draft_professional_document,
        narrate_text_to_audio,
    ])

    # ── Plugin / Self-Improvement tools ──
    from friday.executor.tools.self_improve import write_and_install_new_tool, get_auto_generated_tools
    tools.append(write_and_install_new_tool)
    
    auto_tools = get_auto_generated_tools()
    if auto_tools:
        log.info(f"Dynamically loaded {len(auto_tools)} self-generated tools from auto_tools directory.")
        tools.extend(auto_tools)
    from friday.plugins.manager import load_plugins
    plugins = load_plugins()
    if plugins:
        log.info(f"Dynamically loaded {len(plugins)} tools from plugins directory.")
        tools.extend(plugins)

    # Filter out duplicate tool names and wrap with lifecycle hooks & live EventBus telemetry
    from friday.executor.hooks import wrap_tool_with_hooks

    unique_tools = []
    seen_names = set()
    for tool in tools:
        tool_name = getattr(tool, "name", str(tool))
        if tool_name not in seen_names:
            seen_names.add(tool_name)
            unique_tools.append(wrap_tool_with_hooks(tool))
        else:
            log.warning(f"Duplicate tool ignored: {tool_name}")

    return unique_tools


def _emit_step_telemetry(memory_step: Any, agent: Any = None) -> None:
    """Stream intermediate SmolAgents ActionStep progress into EventBus for live HUD visibility."""
    try:
        from friday.utils.events import event_bus

        step_num = getattr(memory_step, "step_number", None)
        obs = getattr(memory_step, "observations", None)
        err = getattr(memory_step, "error", None)
        action = getattr(memory_step, "action_output", None)
        event_bus.emit(
            "agent_step",
            {
                "step": step_num,
                "observations_preview": str(obs or "")[:240],
                "error": str(err)[:180] if err else "",
                "output_preview": str(action or "")[:180],
            },
        )
    except Exception:
        pass


def get_code_agent(max_steps: int = 250, preferred_model: str = ""):
    """
    Create and return the SmolAgents CodeAgent.

    UNLIMITED configuration:
    - Zero output-token truncation via Unlimited Execution Engine + Auto-Continuation
    - 115+ engineering, MCP stdio, workflow DSL, plugin bundles, task tracker, IDE bridge, browser, studio, swarm, and system tools
    - Lifecycle hooks (.friday/hooks.json) + active Project Rules & Skills progressive instructions
    - Live step callbacks streaming telemetry over EventBus
    - 250 steps per epoch (and run_unlimited_code_task continues infinitely across epochs)
    """
    from smolagents import CodeAgent
    import importlib.util

    log.info("Initializing SmolAgents CodeAgent (UNLIMITED mode)...")

    model = _get_llm_model(preferred_model=preferred_model)
    tools = _get_tools()

    # Load active project rules & skill summaries progressively
    extra_instructions = ""
    try:
        from friday.executor.tools.skills_workflows import load_active_rules_text
        rules_txt = load_active_rules_text(max_chars=3500)
        if rules_txt:
            extra_instructions = f"ACTIVE WORKSPACE RULES:\n{rules_txt}"
    except Exception:
        pass

    # Filter authorized imports to only those currently installed or builtin
    valid_imports = []
    seen = set()
    for imp in AUTHORIZED_IMPORTS:
        base = imp.split('.')[0]
        if base in seen:
            valid_imports.append(imp)
            continue
        try:
            if importlib.util.find_spec(base) is not None or base in sys.builtin_module_names:
                valid_imports.append(imp)
                seen.add(base)
        except Exception:
            pass

    effective_steps = 250 if (not max_steps or int(max_steps) <= 0) else int(max_steps)
    agent = CodeAgent(
        tools=tools,
        model=model,
        instructions=extra_instructions or None,
        additional_authorized_imports=valid_imports,
        max_steps=effective_steps,
        step_callbacks=[_emit_step_telemetry],
        verbosity_level=1,
    )

    log.info(f"CodeAgent ready -- {len(tools)} tools, {len(valid_imports)} authorized imports, max_steps={effective_steps}")

    return agent


def run_unlimited_code_task(task: str, max_steps: int = 0, max_epochs: int = 0, cancel_event: Any = None) -> str:
    """Execute any complex multi-stage objective continuously across unlimited epochs until verified complete."""
    from friday.executor.unlimited import run_agent_unlimited

    return run_agent_unlimited(
        agent_builder_fn=lambda s: get_code_agent(max_steps=s),
        task=task,
        max_steps=max_steps,
        max_epochs=max_epochs,
        cancel_event=cancel_event,
    )
