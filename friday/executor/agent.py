"""
FRIDAY SmolAgents CodeAgent -- LIMITLESS Python code generation & execution.

The most powerful version: 24 tools, expanded imports, IoT control,
full internet access, multi-AI consensus, and no artificial limits.
"""

from __future__ import annotations

from functools import lru_cache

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


def _get_llm_model():
    """Create the LLM model for SmolAgents."""
    settings = get_settings()

    from smolagents import LiteLLMModel

    # If the user selected Groq, but Groq's TPM limit (6k) is too small for our 40+ tools (6.7k+ tokens),
    # we MUST use Google Gemini as the agent execution model to prevent instant crashes.
    if settings.llm_provider == "groq" and settings.google_api_key:
        log.warning("Groq selected, but TPM limit is too small for LIMITLESS tools. Automatically routing CodeAgent to Google Gemini-2.0-Flash (1M TPM, 15 RPM free tier)!")
        return LiteLLMModel(
            model_id="gemini/gemini-2.0-flash",
            api_key=settings.google_api_key,
        )
    elif settings.llm_provider == "groq":
        # No Google key? Fallback to Groq but it will likely crash due to limits.
        return LiteLLMModel(
            model_id=f"groq/{settings.resolved_llm_model}",
            api_key=settings.groq_api_key,
        )
    elif settings.llm_provider == "anthropic":
        return LiteLLMModel(
            model_id=f"anthropic/{settings.resolved_llm_model}",
            api_key=settings.anthropic_api_key,
        )
    elif settings.llm_provider == "ollama":
        log.info(f"SmolAgents CodeAgent: Loading local Ollama Model ({settings.resolved_llm_model}) @ {settings.ollama_url}")
        return LiteLLMModel(
            model_id=f"ollama/{settings.resolved_llm_model}",
            api_base=settings.ollama_url,
        )
    else:
        return LiteLLMModel(
            model_id=f"openai/{settings.resolved_llm_model}",
            api_key=settings.openai_api_key,
        )


def _get_tools():
    """Load ALL custom FRIDAY tools -- the full arsenal."""

    tools = []

    # ── Filesystem tools ──
    from friday.executor.tools.filesystem import (
        read_file, write_file, list_directory, search_files,
        verify_python_syntax, replace_in_file, rename_path
    )
    tools.extend([
        read_file, write_file, list_directory, search_files,
        verify_python_syntax, replace_in_file, rename_path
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

    # ── Parallel Swarm & Orchestration ──
    from friday.executor.tools.orchestrator import orchestrate_subagent_swarm
    tools.append(orchestrate_subagent_swarm)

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
        from friday.executor.tools.agentic_browser import navigate_and_extract_webpage
        tools.append(navigate_and_extract_webpage)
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

    # Filter out duplicate tool names to prevent Agent crash loops
    unique_tools = []
    seen_names = set()
    for tool in tools:
        tool_name = getattr(tool, "name", str(tool))
        if tool_name not in seen_names:
            seen_names.add(tool_name)
            unique_tools.append(tool)
        else:
            log.warning(f"Duplicate tool ignored: {tool_name}")

    return unique_tools


def get_code_agent():
    """
    Create and return the SmolAgents CodeAgent.

    LIMITLESS configuration:
    - 40 custom tools (filesystem, internet, IoT, knowledge, NLP, vision, ML, free APIs)
    - 110+ authorized imports (data science, web, IoT, ML, AI, research)
    - Max 50 steps for deep multi-step reasoning
    - Full vision, semantic search, ML predictions, free API access
    """
    from smolagents import CodeAgent

    log.info("Initializing SmolAgents CodeAgent (LIMITLESS mode)...")

    model = _get_llm_model()
    tools = _get_tools()

    agent = CodeAgent(
        tools=tools,
        model=model,
        additional_authorized_imports=AUTHORIZED_IMPORTS,
        max_steps=50,  # Doubled for complex multi-step reasoning
        verbosity_level=1,
    )

    log.info(f"CodeAgent ready -- {len(tools)} tools, {len(AUTHORIZED_IMPORTS)} authorized imports")

    return agent
