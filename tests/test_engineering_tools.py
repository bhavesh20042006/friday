import json
import re
import shutil
import threading
import time
from pathlib import Path

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.executor.agent import _get_curated_core_tools, _get_tools
from friday.executor.tools import orchestrator as orch_mod
from friday.executor.tools.app_builder import (
    PROJECTS_DIR,
    build_game,
    build_web_app,
    list_built_projects,
    list_dev_servers,
    start_dev_server,
    stop_dev_server,
)
from friday.executor.tools.shell import run_shell_command
from friday.executor.tools.engineering import (
    extract_code_outline,
    grep_search,
    multi_edit_file,
    read_file_lines,
)
from friday.executor.tools.verification import (
    ARTIFACTS_DIR,
    ARTIFACTS_INDEX,
    git_workspace_status,
    list_artifacts,
    run_verification_suite,
    save_artifact,
)


def test_engineering_tools_roundtrip(tmp_path):
    # Test inside workspace scratch path to satisfy _is_safe_path
    scratch_dir = PROJECT_ROOT / "data" / "_test_scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    target = scratch_dir / "sample_mod.py"
    target.write_text(
        "class Alpha:\n"
        "    def run(self, x):\n"
        "        return x + 1\n\n"
        "def helper():\n"
        "    return 'ok'\n",
        encoding="utf-8",
    )

    try:
        outline = extract_code_outline(str(target))
        assert "class Alpha" in outline
        assert "def run(self, x)" in outline
        assert "def helper()" in outline

        excerpt = read_file_lines(str(target), start_line=1, end_line=3)
        assert "1: class Alpha:" in excerpt
        assert "3:         return x + 1" in excerpt

        hits = grep_search("return x \\+ 1", directory=str(scratch_dir))
        assert "sample_mod.py:3" in hits
        assert "> 3:         return x + 1" in hits

        # Atomic rollback when one edit target fails
        failed = multi_edit_file(
            str(target),
            json.dumps([
                {"target": "return x + 1", "replacement": "return x + 2"},
                {"target": "NON_EXISTENT_TEXT", "replacement": "noop"},
            ]),
        )
        assert "No changes applied" in failed
        assert "return x + 1" in target.read_text(encoding="utf-8")

        # Valid atomic multi-edit
        applied = multi_edit_file(
            str(target),
            json.dumps([
                {"target": "return x + 1", "replacement": "return x + 10"},
                {"target": "return 'ok'", "replacement": "return 'verified'"},
            ]),
        )
        assert "Applied 2 atomic edit(s)" in applied
        updated = target.read_text(encoding="utf-8")
        assert "return x + 10" in updated
        assert "return 'verified'" in updated

        # Invalid Python syntax is rejected cleanly
        bad_syntax = multi_edit_file(
            str(target),
            json.dumps([{"target": "return 'verified'", "replacement": "return ("}]),
        )
        assert "SyntaxError" in bad_syntax
        assert "return 'verified'" in target.read_text(encoding="utf-8")
    finally:
        if target.exists():
            target.unlink()
        if scratch_dir.exists():
            scratch_dir.rmdir()


def test_verification_and_artifacts():
    git_stat = git_workspace_status(include_diff_stat=False)
    assert "Branch:" in git_stat

    res = save_artifact(
        filename="_pytest_sample_walkthrough.md",
        content="# Test Artifact\nVerified.",
        artifact_type="walkthrough",
        summary="Pytest verification sample",
    )
    assert "Saved walkthrough artifact" in res

    listing = json.loads(list_artifacts())
    names = [a["filename"] for a in listing["artifacts"]]
    assert "_pytest_sample_walkthrough.md" in names

    compile_check = run_verification_suite(test_path="friday/executor/tools/engineering.py")
    assert "PASSED" in compile_check

    # Clean up test artifact
    art_file = ARTIFACTS_DIR / "_pytest_sample_walkthrough.md"
    if art_file.exists():
        art_file.unlink()
    if ARTIFACTS_INDEX.exists():
        entries = json.loads(ARTIFACTS_INDEX.read_text(encoding="utf-8"))
        entries = [e for e in entries if not e.get("filename", "").startswith(("_pytest_", "verify_"))]
        ARTIFACTS_INDEX.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def test_shell_working_dir_and_sandbox():
    ok = run_shell_command("python -c \"import os; print(os.path.basename(os.getcwd()))\"", working_dir="friday")
    assert "Exit Code: 0" in ok
    assert "friday" in ok.lower()

    blocked = run_shell_command("echo nope", working_dir="../../")
    assert "unauthorized working_dir outside project root" in blocked.lower()


def test_app_and_game_builder_and_devserver():
    app_slug = "pytest_app"
    game_slug = "pytest_game"
    app_dir = PROJECTS_DIR / app_slug
    game_dir = PROJECTS_DIR / game_slug
    created_screenshots = []
    started_server_id = None

    try:
        app_files = json.dumps({
            "index.html": "<!doctype html><html><body><h1>FRIDAY App Studio Test</h1><div id='status'>READY</div></body></html>",
            "app.js": "console.log('app loaded');",
        })
        app_res = build_web_app(
            app_name=app_slug,
            description="Pytest static HTML5 app check",
            stack="html5-app",
            files_json=app_files,
            install_and_build=False,
            launch_preview=False,
        )
        assert f"App Built: {app_slug}" in app_res
        assert "PASSED" in app_res
        assert (app_dir / ".friday_project.json").exists()

        # Start and verify dev server lifecycle directly
        srv_raw = start_dev_server(project_dir=f"projects/{app_slug}")
        srv_info = json.loads(srv_raw)
        started_server_id = srv_info["server_id"]
        assert srv_info["ready"] is True
        assert srv_info["url"].startswith("http://127.0.0.1:")

        active_list = json.loads(list_dev_servers())
        assert any(s["server_id"] == started_server_id for s in active_list)

        stop_msg = stop_dev_server(started_server_id)
        assert started_server_id in stop_msg
        started_server_id = None

        # Build playable HTML5 canvas game and verify live canvas rendering in Chromium
        game_files = json.dumps({
            "index.html": (
                "<!doctype html><html><body>"
                "<canvas id='c' width='320' height='200'></canvas>"
                "<script>"
                "const ctx = document.getElementById('c').getContext('2d');"
                "ctx.fillStyle = '#00f2ff'; ctx.fillRect(10, 10, 100, 100);"
                "</script></body></html>"
            ),
        })
        game_res = build_game(
            game_name=game_slug,
            description="Pytest canvas square renderer",
            engine="html5-canvas",
            files_json=game_files,
            verify_gameplay=True,
            launch_preview=False,
        )
        assert f"Game Built: {game_slug}" in game_res
        assert "Interactive App/Game Verification: PASSED" in game_res
        assert '"rendered": true' in game_res.lower()

        m = re.search(r"Screenshot:\*\*\s*(.+)", game_res)
        if m:
            created_screenshots.append(Path(m.group(1).strip()))

        projects = json.loads(list_built_projects())
        names = {p["name"] for p in projects}
        assert app_slug in names
        assert game_slug in names

        # Project File IDE & live verify roundtrip
        from friday.executor.tools.app_builder import read_project_files, save_project_file, verify_project_live

        file_dump = json.loads(read_project_files(app_slug))
        assert "index.html" in file_dump["files"]
        saved_res = json.loads(
            save_project_file(
                app_slug,
                "index.html",
                "<!doctype html><html><body><h1>FRIDAY Updated App</h1><div id='status'>EDITED</div></body></html>",
            )
        )
        assert saved_res["status"] == "saved"
        live_rep = verify_project_live(app_slug)
        assert "PASSED" in live_rep
        assert "EDITED" in live_rep
        from friday.executor.tools.app_builder import delete_built_project, export_project_zip
        import zipfile
        zip_out = export_project_zip(app_slug)
        assert zip_out.exists()
        with zipfile.ZipFile(zip_out) as zf:
            assert any(n.endswith("index.html") for n in zf.namelist())
        zip_out.unlink(missing_ok=True)
        del_res = delete_built_project(app_slug)
        assert del_res["deleted"] is True
        for s in json.loads(list_dev_servers()):
            if s.get("project") in (app_slug, game_slug):
                stop_dev_server(s["server_id"])
        m2 = re.search(r"Screenshot:\*\*\s*(.+)", live_rep)
        if m2:
            created_screenshots.append(Path(m2.group(1).strip()))
    finally:
        if started_server_id:
            stop_dev_server(started_server_id)
        for pdir in (app_dir, game_dir):
            for _ in range(5):
                if not pdir.exists():
                    break
                shutil.rmtree(pdir, ignore_errors=True)
                if pdir.exists():
                    time.sleep(0.25)
        for shot in created_screenshots:
            if shot.exists():
                shot.unlink()
        for art_name in (f"app_{app_slug}.md", f"game_{game_slug}.md"):
            art_file = ARTIFACTS_DIR / art_name
            if art_file.exists():
                art_file.unlink()
        if ARTIFACTS_INDEX.exists():
            entries = json.loads(ARTIFACTS_INDEX.read_text(encoding="utf-8"))
            entries = [e for e in entries if e.get("filename") not in (f"app_{app_slug}.md", f"game_{game_slug}.md")]
            ARTIFACTS_INDEX.write_text(json.dumps(entries, indent=2), encoding="utf-8")
        for log_file in (DATA_DIR / "logs").glob(f"devserver_{app_slug}_*.log"):
            try:
                log_file.unlink(missing_ok=True)
            except PermissionError:
                pass
        for log_file in (DATA_DIR / "logs").glob(f"devserver_{game_slug}_*.log"):
            try:
                log_file.unlink(missing_ok=True)
            except PermissionError:
                pass


def test_subagent_registry_board_and_pipeline(tmp_path, monkeypatch):
    monkeypatch.setattr(orch_mod, "REGISTRY_FILE", tmp_path / "registry.json")
    monkeypatch.setattr(orch_mod, "BOARD_FILE", tmp_path / "board.json")

    def fake_turn(subagent_id, role, agent_type, user_msg, history=None, max_steps=15):
        out = f"FAKE_RESULT[{role}:{agent_type}] -> {user_msg[:40]}"
        new_hist = list(history or []) + [
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": out},
        ]
        with orch_mod._SUBAGENT_LOCK:
            reg = orch_mod._load_registry()
            rec = reg.get(subagent_id, {})
            rec.update({
                "status": "completed",
                "updated_at": time.time(),
                "duration_sec": 0.05,
                "result": out,
                "history": new_hist,
            })
            reg[subagent_id] = rec
            orch_mod._save_registry(reg)
        orch_mod._append_board(f"{role} ({subagent_id})", "result", out)
        return {"subagent_id": subagent_id, "status": "completed", "duration_sec": 0.05, "result": out}

    monkeypatch.setattr(orch_mod, "_execute_subagent_turn", fake_turn)

    spawned = json.loads(
        orch_mod.spawn_subagent(
            role="Game Physics Engineer",
            task="Design neon Pong physics loop",
            agent_type="game_engineer",
            background=False,
        )
    )
    sub_id = spawned["subagent_id"]
    assert spawned["status"] == "completed"
    assert "FAKE_RESULT[Game Physics Engineer:game_engineer]" in spawned["result"]

    listed = json.loads(orch_mod.list_subagents())
    assert any(s["subagent_id"] == sub_id for s in listed)

    fetched = json.loads(orch_mod.get_subagent_result(sub_id))
    assert fetched["subagent_id"] == sub_id
    assert len(fetched["history"]) == 2

    follow = json.loads(orch_mod.message_subagent(sub_id, "Add particle trail", wait_for_reply=True))
    assert "Add particle trail" in follow["result"]

    # Test background kill path using a controlled blocker
    release = threading.Event()

    def blocked_turn(subagent_id, role, agent_type, user_msg, history=None, max_steps=15):
        release.wait(timeout=2.0)
        return {"subagent_id": subagent_id, "status": "killed", "duration_sec": 0.01, "result": ""}

    monkeypatch.setattr(orch_mod, "_execute_subagent_turn", blocked_turn)
    bg = json.loads(orch_mod.spawn_subagent(role="Watcher", task="Wait", background=True))
    kill_msg = orch_mod.kill_subagent(bg["subagent_id"])
    release.set()
    assert bg["subagent_id"] in kill_msg
    assert json.loads(orch_mod.get_subagent_result(bg["subagent_id"]))["status"] == "killed"

    # Test Swarm Board & Staged Pipeline
    monkeypatch.setattr(orch_mod, "_execute_subagent_turn", fake_turn)
    orch_mod.post_swarm_board("qa_auditor", "smoke", "All clear")
    board = json.loads(orch_mod.read_swarm_board(limit=10))
    assert any(b["topic"] == "smoke" and b["message"] == "All clear" for b in board)

    stages = json.dumps([
        {"name": "Plan", "parallel": [{"role": "Architect", "agent_type": "architect", "task": "Draft schema"}]},
        {"name": "Build", "parallel": [{"role": "Builder", "agent_type": "builder", "task": "Implement UI"}]},
    ])
    pipe_report = orch_mod.run_agent_pipeline("Build sample dashboard", stages_json=stages)
    assert "FRIDAY Staged Pipeline Report" in pipe_report
    assert "Architect" in pipe_report
    assert "Builder" in pipe_report

    # Test build_project_with_squad end-to-end return & slug path
    from friday.executor.tools import app_builder as ab_mod
    monkeypatch.setattr(ab_mod, "build_web_app", lambda *a, **kw: "FALLBACK_SQUAD_APP_OK")
    sq_report = orch_mod.build_project_with_squad("pytest_squad_app", "app", "html5-app", "Demo squad build")
    assert "FRIDAY Staged Pipeline Report" in sq_report
    assert "FALLBACK_SQUAD_APP_OK" in sq_report
    # Clean pipeline artifact if generated
    if ARTIFACTS_INDEX.exists():
        entries = json.loads(ARTIFACTS_INDEX.read_text(encoding="utf-8"))
        kept = []
        for e in entries:
            if any(k in e.get("summary", "") for k in ("Build sample dashboard", "pytest_squad_app")):
                f = ARTIFACTS_DIR / e["filename"]
                if f.exists():
                    f.unlink()
            else:
                kept.append(e)
        ARTIFACTS_INDEX.write_text(json.dumps(kept, indent=2), encoding="utf-8")


def test_unlimited_engine_continuation_and_compaction(monkeypatch):
    from friday.executor import unlimited as unl_mod

    ep = unl_mod.UnlimitedEndpoint("google", "gemini-2.5-flash", max_output_tokens=65536)
    monkeypatch.setattr(unl_mod, "discover_unlimited_endpoints", lambda: [ep])

    calls = {"n": 0}

    def fake_single(endpoint, norm_messages, temperature=0.4, timeout_sec=150.0):
        calls["n"] += 1
        if calls["n"] == 1:
            return unl_mod.EndpointResult(
                text="PART_1_START\nfunction gameLoop() { return 42; }\n",
                finish_reason="MAX_TOKENS",
                provider="google",
                model_id="gemini-2.5-flash",
                truncated=True,
            )
        return unl_mod.EndpointResult(
            text="function gameLoop() { return 42; }\nPART_2_END_COMPLETE",
            finish_reason="STOP",
            provider="google",
            model_id="gemini-2.5-flash",
            truncated=False,
        )

    monkeypatch.setattr(unl_mod, "_invoke_single_turn", fake_single)
    stitched = unl_mod.generate_unlimited([{"role": "user", "content": "Generate huge game"}], max_chunks=0)
    assert calls["n"] == 2
    assert "PART_1_START" in stitched
    assert "PART_2_END_COMPLETE" in stitched
    # Overlap trimming ensures gameLoop line wasn't duplicated twice consecutively at splice
    assert stitched.count("function gameLoop()") == 1

    # Multi-epoch continuation when agent hits max steps
    epoch_calls = {"n": 0}

    class FakeAgent:
        def run(self, task_text):
            epoch_calls["n"] += 1
            if epoch_calls["n"] == 1:
                return "Reached max steps before finishing."
            return "GOAL_VERIFIED_EPOCH_2"

    epoch_out = unl_mod.run_agent_unlimited(lambda s: FakeAgent(), "Build full RPG game")
    assert epoch_calls["n"] == 2
    assert epoch_out == "GOAL_VERIFIED_EPOCH_2"

    # Message compaction preserves system + original task + recent turns
    long_msgs = [{"role": "system", "content": "SYS_RULE"}, {"role": "user", "content": "ORIGINAL_TASK"}]
    for i in range(30):
        long_msgs.append({"role": "assistant", "content": f"Step {i} output " + ("x" * 6000)})
    compacted = unl_mod.compact_messages_unlimited(long_msgs, max_context_chars=30000, keep_recent=4)
    assert compacted[0]["content"] == "SYS_RULE"
    assert compacted[1]["content"] == "ORIGINAL_TASK"
    assert "COMPACTED PRIOR PROGRESS" in compacted[2]["content"]
    assert len(compacted) == 7


def test_unlimited_goal_daemon(tmp_path, monkeypatch):
    monkeypatch.setattr(orch_mod, "GOALS_FILE", tmp_path / "goals.json")
    monkeypatch.setattr(orch_mod, "BOARD_FILE", tmp_path / "board.json")

    from friday.executor import agent as agent_mod
    cycle_hits = {"n": 0}

    def fake_unlimited_task(task, max_steps=0, max_epochs=0, cancel_event=None):
        cycle_hits["n"] += 1
        if cycle_hits["n"] >= 2:
            return "GOAL_COMPLETE: all checks verified"
        return "Cycle 1 progress recorded"

    monkeypatch.setattr(agent_mod, "run_unlimited_code_task", fake_unlimited_task)
    launched = json.loads(
        orch_mod.launch_unlimited_goal(
            goal_name="Test Infinite Loop",
            objective="Iterate until GOAL_COMPLETE",
            verify_cmd="",
            max_cycles=0,
        )
    )
    gid = launched["goal_id"]
    deadline = time.time() + 10.0
    final_rec = None
    while time.time() < deadline:
        goals = json.loads(orch_mod.list_goals())
        match = next((g for g in goals if g["goal_id"] == gid), None)
        if match and match["status"] == "completed":
            final_rec = match
            break
        time.sleep(0.2)
    assert final_rec is not None
    assert final_rec["cycles_completed"] == 2
    assert "GOAL_COMPLETE" in final_rec["last_output"]


def test_multifile_marker_and_vite_scaffold(tmp_path):
    from friday.executor.tools.app_builder import _ensure_vite_support_files, _parse_files_json_response

    raw = (
        "<<<FILE: index.html>>>\n"
        "<!doctype html><html><body><div id='root'></div></body></html>\n"
        "<<<END_FILE>>>\n"
        "<<<FILE: src/App.tsx>>>\n"
        'export default function App() { return <h1>"Hello"\nWorld</h1>; }\n'
        "<<<END_FILE>>>\n"
    )
    parsed = _parse_files_json_response(raw)
    assert "index.html" in parsed
    assert "src/App.tsx" in parsed
    assert '"Hello"' in parsed["src/App.tsx"]

    (tmp_path / "package.json").write_text('{"name":"demo"}', encoding="utf-8")
    added = _ensure_vite_support_files(tmp_path, list(parsed.keys()))
    assert "vite.config.ts" in added
    assert "tsconfig.json" in added
    assert (tmp_path / "vite.config.ts").exists()


def test_rules_skills_automations_and_slash_commands(tmp_path, monkeypatch):
    from friday.executor.tools import skills_workflows as sw
    from friday.executor import slash_commands as sc
    from friday.executor import unlimited as unl_mod
    from friday.utils.events import event_bus

    monkeypatch.setattr(sw, "RULES_DIR", tmp_path / "rules")
    monkeypatch.setattr(sw, "SKILLS_DIR", tmp_path / "skills")
    monkeypatch.setattr(sw, "AUTO_FILE", tmp_path / "autos.json")
    sw.RULES_DIR.mkdir(parents=True, exist_ok=True)
    sw.SKILLS_DIR.mkdir(parents=True, exist_ok=True)

    sw.create_project_rule("code_style", "Always write clean TypeScript.")
    rules = json.loads(sw.list_project_rules())
    assert len(rules) == 1 and "Always write clean TypeScript" in sw.load_active_rules_text()

    sw.create_skill("game_polish", "60FPS Game polish checklist", "1. Delta time\n2. SFX")
    skills = json.loads(sw.list_skills())
    assert len(skills) == 1 and skills[0]["name"] == "game_polish"

    help_res = sc.dispatch_slash_command("/help")
    assert help_res and "/game" in help_res["response"] and "/app" in help_res["response"]

    monkeypatch.setattr(unl_mod, "generate_unlimited", lambda *a, **kw: "# Architecture Plan\n- Step 1\n- Step 2")
    plan_res = sc.dispatch_slash_command("/plan Build a Chess Engine")
    assert plan_res and "Architecture Plan" in plan_res["response"]
    if ARTIFACTS_INDEX.exists():
        entries = json.loads(ARTIFACTS_INDEX.read_text(encoding="utf-8"))
        kept = []
        for e in entries:
            if "Build a Chess Engine" in e.get("summary", ""):
                p = ARTIFACTS_DIR / e["filename"]
                if p.exists():
                    p.unlink()
            else:
                kept.append(e)
        ARTIFACTS_INDEX.write_text(json.dumps(kept, indent=2), encoding="utf-8")

    # Event ring check
    event_bus.emit("pytest_probe", {"ok": True})
    recent = event_bus.get_recent_events(since_id=0, limit=20)
    assert any(ev["event"] == "pytest_probe" and ev["data"].get("ok") is True for ev in recent)


def test_agent_tool_wiring():
    from friday.executor.agent import get_code_agent

    curated_names = {getattr(t, "name", str(t)) for t in _get_curated_core_tools()}
    full_names = {getattr(t, "name", str(t)) for t in _get_tools()}

    expected = {
        "grep_search",
        "read_file_lines",
        "extract_code_outline",
        "multi_edit_file",
        "git_workspace_status",
        "git_diff_inspect",
        "git_checkpoint",
        "run_verification_suite",
        "save_artifact",
        "list_artifacts",
        "audit_live_webpage",
        "verify_interactive_app",
        "build_web_app",
        "build_game",
        "upgrade_project",
        "list_built_projects",
        "read_project_files",
        "save_project_file",
        "verify_project_live",
        "start_dev_server",
        "stop_dev_server",
        "list_dev_servers",
        "create_project_rule",
        "list_project_rules",
        "create_skill",
        "list_skills",
        "schedule_automation",
        "list_automations",
        "stop_automation",
        "spawn_subagent",
        "message_subagent",
        "list_subagents",
        "get_subagent_result",
        "kill_subagent",
        "post_swarm_board",
        "read_swarm_board",
        "run_agent_pipeline",
        "build_project_with_squad",
        "launch_unlimited_goal",
        "stop_goal",
        "list_goals",
        "orchestrate_subagent_swarm",
    }
    assert expected.issubset(curated_names)
    assert expected.issubset(full_names)
    assert get_code_agent().max_steps == 250
