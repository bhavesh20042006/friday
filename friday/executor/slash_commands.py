"""
FRIDAY Slash Workflow Dispatcher.

Direct, zero-ambiguity commands inspired by & surpassing Antigravity workflows (W01-W20):
  /app [name:] <description>         - Build, compile, launch & Chromium-verify a full Web App
  /game [name:] <description>        - Build, launch & Chromium-gameplay-verify a 60FPS Game
  /swarm <task1> | <task2> | ...     - Run parallel tool-armed subagents simultaneously
  /subagent [role:] <task>           - Launch a persistent Unlimited background subagent
  /pipeline <objective>              - Run 3-stage Architect -> Parallel Builders -> QA Verifier
  /goal [name:] <objective>          - Launch continuous Unlimited Goal Daemon until verified
  /plan <objective>                  - Generate & save an architecture plan artifact (plan_*.md)
  /audit <url>                       - Run headless Chromium audit on a live URL
  /rule <name>: <instructions>       - Save persistent Project Rule under .friday/rules/
  /cron <seconds> <name>: <task>     - Schedule recurring background Automation
  /help                              - List all slash workflow commands
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, Optional

from friday.utils.events import event_bus


def _split_name_and_body(raw: str, default_prefix: str) -> tuple[str, str]:
    txt = raw.strip()
    if ":" in txt:
        head, tail = txt.split(":", 1)
        if len(head.strip().split()) <= 5 and tail.strip():
            return head.strip(), tail.strip()
    words = [re.sub(r"[^a-zA-Z0-9]+", "", w).lower() for w in txt.split()[:3]]
    words = [w for w in words if w]
    slug = "_".join(words) if words else f"{default_prefix}_{int(time.time()) % 10000}"
    return f"{default_prefix}_{slug}"[:36], txt


def dispatch_slash_command(user_text: str) -> Optional[Dict[str, Any]]:
    raw = (user_text or "").strip()
    if not raw.startswith("/"):
        return None

    parts = raw.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    known = {
        "/help", "/app", "/game", "/squad", "/swarm", "/subagent",
        "/pipeline", "/goal", "/plan", "/audit", "/rule", "/cron",
        "/agent", "/workflow", "/mcp", "/hook",
    }
    if cmd not in known:
        return None

    event_bus.emit("slash_command", {"command": cmd, "arg_preview": arg[:120]})

    if cmd == "/help":
        help_text = (
            "### F.R.I.D.A.Y. Unlimited Engineering Workflows\n\n"
            "- `/game [name:] <description>` — Synthesize, launch & Chromium-verify a 60FPS playable game\n"
            "- `/app [name:] <description>` — Synthesize, build (`Vite`/`HTML5`/`FastAPI`), launch & verify a web app\n"
            "- `/squad [game|app] [name:] <description>` — Dispatch a 3-Agent Unlimited Squad (`Architect -> Builder -> QA Verifier`)\n"
            "- `/subagent [role:] <task>` — Spawn a persistent Unlimited background subagent\n"
            "- `/swarm <task1> | <task2> | ...` — Dispatch parallel tool-armed Swarm workers\n"
            "- `/pipeline <objective>` — Run Architect -> Parallel Builders -> QA Verifier pipeline\n"
            "- `/goal [name:] <objective>` — Start a continuous Unlimited Goal Daemon\n"
            "- `/plan <objective>` — Draft and save a reviewable architecture plan artifact\n"
            "- `/agent <task>` — Run Unlimited multi-epoch CodeAgent directly on any engineering task\n"
            "- `/workflow <python_script>` — Run a programmable Python Workflow DSL script (`parallel`, `phase`, `agent`, `call_tool`)\n"
            "- `/mcp [discover|list|resources]` — Inspect or probe live stdio MCP servers\n"
            "- `/hook list` — List registered lifecycle hooks (`.friday/hooks.json`)\n"
            "- `/audit <url>` — Run headless Chromium console/HTTP/DOM audit on a live URL\n"
            "- `/rule <name>: <instructions>` — Persist a Project Rule in `.friday/rules/`\n"
            "- `/cron <seconds | 5-field cron> <name>: <directive>` — Schedule persistent recurring runs\n"
        )
        return {"response": help_text, "intent": "workflow_help", "execution_result": ""}

    if cmd in ("/app", "/game"):
        if not arg:
            return {
                "response": f"Please describe what you want me to build after `{cmd}` (e.g. `{cmd} neon_pong: Two-player neon Pong with combos`).",
                "intent": f"workflow_{cmd[1:]}",
                "execution_result": "",
            }
        kind = "game" if cmd == "/game" else "app"
        name, spec = _split_name_and_body(arg, kind)
        if kind == "game":
            from friday.executor.tools.app_builder import build_game
            engine = "threejs-3d" if ("3d" in spec.lower() or "three" in spec.lower()) else ("pygame" if "pygame" in spec.lower() else "html5-canvas")
            report = build_game(name, spec, engine, "", True, True)
        else:
            from friday.executor.tools.app_builder import build_web_app
            stack = "fastapi-fullstack" if "fastapi" in spec.lower() else ("react-vite" if "react" in spec.lower() else "html5-app")
            report = build_web_app(name, spec, stack, "", True, True)

        url_match = re.search(r"http://127\.0\.0\.1:\d+", report)
        summary = (
            f"Built **{kind}** `{name}` cleanly in **Unlimited Mode**."
            + (f"\n\nLive Preview URL: {url_match.group(0)}" if url_match else "")
        )
        return {"response": summary, "intent": f"build_{kind}", "execution_result": report}

    if cmd == "/squad":
        if not arg:
            return {"response": "Usage: `/squad game neon_racer: ...` or `/squad app crm_pro: ...`", "intent": "squad", "execution_result": ""}
        tokens = arg.split(None, 1)
        kind = "app"
        body = arg
        if tokens[0].lower() in ("game", "app") and len(tokens) > 1:
            kind = tokens[0].lower()
            body = tokens[1]
        name, spec = _split_name_and_body(body, kind)
        tech = (
            ("threejs-3d" if "3d" in spec.lower() else ("pygame" if "pygame" in spec.lower() else "html5-canvas"))
            if kind == "game"
            else ("fastapi-fullstack" if "fastapi" in spec.lower() else ("html5-app" if "html5" in spec.lower() else "react-vite"))
        )
        from friday.executor.tools.orchestrator import build_project_with_squad
        report = build_project_with_squad(name, kind, tech, spec)
        url_match = re.search(r"http://127\.0\.0\.1:\d+", report)
        return {
            "response": f"3-Agent Unlimited Squad built **{kind}** `{name}` (`{tech}`)." + (f"\n\nLive Preview URL: {url_match.group(0)}" if url_match else ""),
            "intent": f"squad_{kind}",
            "execution_result": report,
        }

    if cmd == "/subagent":
        if not arg:
            return {"response": "Usage: `/subagent <Role>: <task description>`", "intent": "subagent", "execution_result": ""}
        from friday.executor.tools.orchestrator import spawn_subagent
        role, task = _split_name_and_body(arg, "Specialist")
        res = spawn_subagent(role, task, "builder", True, 0)
        return {
            "response": f"Spawned Unlimited background subagent **{role}**.",
            "intent": "subagent_spawn",
            "execution_result": res,
        }

    if cmd == "/swarm":
        tasks = [t.strip() for t in arg.split("|") if t.strip()]
        if not tasks:
            return {"response": "Usage: `/swarm Task 1 | Task 2 | Task 3`", "intent": "swarm", "execution_result": ""}
        from friday.executor.tools.orchestrator import orchestrate_subagent_swarm
        report = orchestrate_subagent_swarm(json.dumps(tasks), True)
        return {
            "response": f"Parallel Unlimited Swarm completed across **{len(tasks)}** concurrent worker(s).",
            "intent": "swarm_orchestration",
            "execution_result": report,
        }

    if cmd == "/pipeline":
        if not arg:
            return {"response": "Usage: `/pipeline <objective>`", "intent": "pipeline", "execution_result": ""}
        from friday.executor.tools.orchestrator import run_agent_pipeline
        report = run_agent_pipeline(arg, "")
        return {
            "response": "3-Stage Unlimited Engineering Pipeline (**Architect -> Parallel Builders -> QA Verifier**) finished.",
            "intent": "pipeline_execution",
            "execution_result": report,
        }

    if cmd == "/goal":
        if not arg:
            return {"response": "Usage: `/goal <Goal Name>: <objective>`", "intent": "goal", "execution_result": ""}
        from friday.executor.tools.orchestrator import launch_unlimited_goal
        gname, gobj = _split_name_and_body(arg, "Goal")
        res = launch_unlimited_goal(gname, gobj, "", 0)
        return {
            "response": f"Launched Unlimited Continuous Goal Daemon **{gname}**.",
            "intent": "goal_launch",
            "execution_result": res,
        }

    if cmd == "/plan":
        if not arg:
            return {"response": "Usage: `/plan <feature or system objective>`", "intent": "plan", "execution_result": ""}
        from friday.executor.unlimited import generate_unlimited
        from friday.executor.tools.verification import save_artifact
        plan_md = generate_unlimited(
            [
                {
                    "role": "system",
                    "content": (
                        "You are F.R.I.D.A.Y. Principal Software Architect. Produce a sharp, actionable "
                        "implementation plan with file layout, module contracts, risk checks, and concrete verification steps."
                    ),
                },
                {"role": "user", "content": f"Create a complete implementation plan for:\n{arg}"},
            ],
            temperature=0.35,
            max_chunks=0,
        )
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", arg[:32]).strip("_").lower() or "architecture"
        save_artifact(f"plan_{slug}.md", plan_md, "plan", f"Plan: {arg[:65]}")
        return {"response": plan_md, "intent": "architecture_plan", "execution_result": f"Saved artifact: plan_{slug}.md"}

    if cmd == "/audit":
        if not arg:
            return {"response": "Usage: `/audit http://127.0.0.1:5000/`", "intent": "audit", "execution_result": ""}
        from friday.executor.tools.agentic_browser import audit_live_webpage
        report = audit_live_webpage(arg, wait_ms=2000, capture_screenshot=True)
        return {"response": f"Completed live Chromium audit for `{arg}`.", "intent": "browser_audit", "execution_result": report}

    if cmd == "/rule":
        if not arg:
            return {"response": "Usage: `/rule <Rule Name>: <instructions>`", "intent": "rule", "execution_result": ""}
        from friday.executor.tools.skills_workflows import create_project_rule
        rname, rbody = _split_name_and_body(arg, "rule")
        msg = create_project_rule(rname, rbody)
        return {"response": msg, "intent": "rule_saved", "execution_result": ""}

    if cmd == "/agent":
        if not arg:
            return {"response": "Usage: `/agent <engineering task or repo directive>`", "intent": "agent_unlimited", "execution_result": ""}
        from friday.executor.agent import run_unlimited_code_task
        out = run_unlimited_code_task(arg, max_steps=0, max_epochs=0)
        return {
            "response": "Completed **Unlimited Multi-Epoch CodeAgent** execution.",
            "intent": "agent_unlimited",
            "execution_result": out,
        }

    if cmd == "/workflow":
        if not arg:
            return {"response": "Usage: `/workflow <python script using phase/parallel/agent/call_tool>`", "intent": "workflow_dsl", "execution_result": ""}
        from friday.executor.tools.workflows_dsl import run_workflow_script
        out = run_workflow_script(arg, description="Slash Workflow Run")
        return {
            "response": "Executed **Programmable Workflow DSL** script.",
            "intent": "workflow_dsl",
            "execution_result": out,
        }

    if cmd == "/mcp":
        from friday.executor.tools.mcp_tools import mcp_discover_tools, mcp_list_resources, mcp_list_servers
        sub = arg.lower().strip()
        if sub == "discover":
            res = mcp_discover_tools("")
            return {"response": "Scanned enabled stdio **MCP servers**.", "intent": "mcp_discover", "execution_result": res}
        if sub == "resources":
            res = mcp_list_resources("")
            return {"response": "Listed exposed **MCP resources**.", "intent": "mcp_resources", "execution_result": res}
        res = mcp_list_servers()
        return {"response": "Live **MCP Server & Tool Registry** status.", "intent": "mcp_status", "execution_result": res}

    if cmd == "/hook":
        from friday.executor.hooks import list_lifecycle_hooks
        return {"response": "Registered **Lifecycle Hooks** (`.friday/hooks.json`).", "intent": "hooks_list", "execution_result": list_lifecycle_hooks()}

    if cmd == "/cron":
        m_cron = re.match(r"^(\S+\s+\S+\s+\S+\s+\S+\s+\S+)\s+(.+)$", arg)
        m_sec = re.match(r"^(\d+)\s+(.+)$", arg)
        from friday.executor.tools.skills_workflows import schedule_automation
        if m_cron:
            cron_expr = m_cron.group(1)
            cname, cdir = _split_name_and_body(m_cron.group(2), "auto")
            res = schedule_automation(cname, cdir, 3600, 0, cron_expr)
            return {"response": f"Scheduled persistent cron Automation **{cname}** (`{cron_expr}`).", "intent": "automation_scheduled", "execution_result": res}
        if m_sec:
            interval = int(m_sec.group(1))
            cname, cdir = _split_name_and_body(m_sec.group(2), "auto")
            res = schedule_automation(cname, cdir, interval, 0, "")
            return {"response": f"Scheduled recurring Automation **{cname}** every {interval}s.", "intent": "automation_scheduled", "execution_result": res}
        return {"response": "Usage: `/cron <interval_seconds | 5-field cron> <Name>: <directive>`", "intent": "cron", "execution_result": ""}

    return None
