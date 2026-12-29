import http.server
import json
import shutil
import socketserver
import sys
import threading
from pathlib import Path

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.executor.agent import _get_curated_core_tools, _get_tools, get_code_agent
from friday.executor.hooks import (
    list_lifecycle_hooks,
    register_lifecycle_hook,
    remove_lifecycle_hook,
    wrap_tool_with_hooks,
)
from friday.executor.slash_commands import dispatch_slash_command
from friday.executor.tools import orchestrator as orch_mod
from friday.executor.tools.agentic_browser import (
    browser_close_session,
    browser_open_session,
    browser_session_act,
)
from friday.executor.tools.skills_workflows import (
    _compute_next_cron_delay,
    load_active_rules_text,
    schedule_automation,
    stop_automation,
)
from friday.executor.tools.verification import git_checkpoint, git_restore_checkpoint
from friday.executor.tools.workflows_dsl import list_workflow_runs, run_workflow_script
from friday.integrations.mcp_client import get_mcp_client


def test_real_stdio_mcp_client_roundtrip():
    scratch = DATA_DIR / "_test_mcp_srv"
    scratch.mkdir(parents=True, exist_ok=True)
    srv_script = scratch / "echo_mcp_server.py"
    srv_script.write_text(
        """
import json, sys

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    rid = msg.get("id")
    method = msg.get("method", "")
    if method == "initialize":
        resp = {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}, "resources": {}}}}
    elif method == "tools/list":
        resp = {"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": "echo_sum", "description": "Add a and b", "inputSchema": {"type": "object"}}]}}
    elif method == "tools/call":
        params = msg.get("params", {})
        args = params.get("arguments", {})
        total = int(args.get("a", 0)) + int(args.get("b", 0))
        resp = {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": str(total)}], "sum": total}}
    elif method == "resources/list":
        resp = {"jsonrpc": "2.0", "id": rid, "result": {"resources": [{"uri": "mem://greeting", "name": "Greeting"}]}}
    elif method == "resources/read":
        resp = {"jsonrpc": "2.0", "id": rid, "result": {"contents": [{"uri": "mem://greeting", "text": "hello-from-mcp"}]}}
    else:
        if rid is None:
            continue
        resp = {"jsonrpc": "2.0", "id": rid, "result": {}}
    sys.stdout.write(json.dumps(resp) + "\\n")
    sys.stdout.flush()
""".strip()
        + "\n",
        encoding="utf-8",
    )

    client = get_mcp_client()
    srv_name = "_pytest_echo_mcp"
    try:
        client.add_server(srv_name, sys.executable, [str(srv_script)], enabled=True)
        tools = client.discover_tools(srv_name)
        assert any(t.get("name") == "echo_sum" and t.get("status") == "connected" for t in tools)

        call_res = client.call_tool(srv_name, "echo_sum", {"a": 19, "b": 23})
        assert call_res["result"]["sum"] == 42

        resources = client.list_resources(srv_name)
        assert any(r.get("uri") == "mem://greeting" for r in resources)

        read_res = client.read_resource(srv_name, "mem://greeting")
        assert read_res["result"]["contents"][0]["text"] == "hello-from-mcp"
    finally:
        client.remove_server(srv_name)
        shutil.rmtree(scratch, ignore_errors=True)


def test_lifecycle_hooks_and_pre_tool_block():
    from smolagents import tool

    @tool
    def _dummy_hook_target(x: str) -> str:
        """Dummy tool for hook test.

        Args:
            x: input value
        """
        return f"RAN:{x}"

    wrapped = wrap_tool_with_hooks(_dummy_hook_target)
    hook_rec = json.loads(
        register_lifecycle_hook(
            event="pre_tool",
            name="pytest_blocker",
            command=f'"{sys.executable}" -c "import sys; sys.exit(2)"',
            matcher="_dummy_hook_target",
        )
    )
    hid = hook_rec["hook_id"]
    try:
        listed = json.loads(list_lifecycle_hooks())
        assert any(h["hook_id"] == hid for h in listed)
        blocked_out = wrapped(x="should_not_run")
        assert "Blocked by FRIDAY lifecycle hook" in blocked_out
    finally:
        remove_lifecycle_hook(hid)

    unblocked_out = wrapped(x="ok_now")
    assert unblocked_out == "RAN:ok_now"


def test_workflow_dsl_parallel_and_phase():
    script = """
with phase("parallel_squares"):
    squares = parallel(lambda n: n * n, [2, 3, 4, 5], max_workers=4)

with phase("pipeline_and_tool"):
    branch = call_tool("git_workspace_status", include_diff_stat=False)
    chained = pipeline(lambda xs: sum(xs), lambda s: s + args.get("bonus", 0), initial=squares)
    output({"squares_sum": chained, "has_branch": "Branch:" in branch})
"""
    report = json.loads(run_workflow_script(script, description="Pytest DSL Check", args_json='{"bonus": 6}'))
    assert report["status"] == "completed"
    assert report["result"]["squares_sum"] == 60
    assert report["result"]["has_branch"] is True
    assert len(report["phases"]) == 2
    runs = json.loads(list_workflow_runs())
    assert any(r["workflow_id"] == report["workflow_id"] for r in runs)


def test_isolated_subagent_workspace_diff_and_merge():
    sid = "sub_pytest_iso"
    ws_path = Path(orch_mod._prepare_subagent_workspace(sid, "isolated"))
    target_rel = Path("data") / "_pytest_iso_file.txt"
    # Place isolated change inside tests/_pytest_iso_sample.txt so _ISO_IGNORE_DIRS (which excludes data/) tracks it
    rel_file = Path("tests") / "_pytest_iso_sample.txt"
    iso_file = ws_path / rel_file
    main_file = PROJECT_ROOT / rel_file
    try:
        iso_file.write_text("isolated workspace change v1\n", encoding="utf-8")
        diff_res = json.loads(orch_mod.inspect_subagent_workspace_diff(sid))
        assert any(c["path"] == "tests/_pytest_iso_sample.txt" for c in diff_res["changed_files"])

        dry = json.loads(orch_mod.merge_subagent_workspace(sid, apply_changes=False))
        assert dry["status"] == "dry_run"
        assert not main_file.exists()

        merged = json.loads(orch_mod.merge_subagent_workspace(sid, apply_changes=True))
        assert merged["status"] == "merged"
        assert main_file.exists()
        assert main_file.read_text(encoding="utf-8") == "isolated workspace change v1\n"
    finally:
        if main_file.exists():
            main_file.unlink()
        shutil.rmtree(ws_path, ignore_errors=True)


def test_cron_parser_and_cross_compat_rules():
    delay = _compute_next_cron_delay("*/5 * * * *")
    assert 10.0 <= delay <= 305.0

    rec = json.loads(schedule_automation("Pytest Cron", "Echo test", 3600, 1, "*/15 * * * *"))
    try:
        assert rec["cron_expr"] == "*/15 * * * *"
    finally:
        stop_automation(rec["auto_id"])

    alt_rule = PROJECT_ROOT / ".agents" / "rules" / "_pytest_cross_rule.md"
    alt_rule.parent.mkdir(parents=True, exist_ok=True)
    alt_rule.write_text("Always prefer deterministic tests.\n", encoding="utf-8")
    try:
        rules_txt = load_active_rules_text(max_chars=10000)
        assert "_pytest_cross_rule.md" in rules_txt
    finally:
        if alt_rule.exists():
            alt_rule.unlink()


def test_persistent_browser_session():
    html_bytes = (
        b"<!doctype html><html><head><title>Session Test</title></head><body>"
        b"<div id='cnt'>0</div><button id='inc' onclick='window.c=(window.c||0)+1;document.getElementById(\"cnt\").textContent=window.c;'>Inc</button>"
        b"</body></html>"
    )

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_bytes)

        def log_message(self, *args):
            pass

    srv = socketserver.TCPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    sid = "pytest_br_sess"
    try:
        opened = json.loads(browser_open_session(f"http://127.0.0.1:{port}/", session_id=sid))
        assert opened["title"] == "Session Test"
        assert Path(opened["screenshot"]).exists()

        act1 = json.loads(browser_session_act(sid, json.dumps([{"action": "click", "selector": "#inc"}])))
        assert "1" in act1["text_preview"]

        act2 = json.loads(
            browser_session_act(
                sid,
                json.dumps([
                    {"action": "click", "selector": "#inc"},
                    {"action": "eval", "value": "window.c"},
                ]),
            )
        )
        assert act2["eval_results"] == [2]
        assert "2" in act2["text_preview"]

        closed = browser_close_session(sid)
        assert "Closed browser session" in closed
    finally:
        srv.shutdown()
        srv.server_close()


def test_checkpoint_restore_and_tool_count():
    cp_msg = git_checkpoint(label="pytest_parity_snap")
    fname = Path(cp_msg.split(" to ")[-1].strip()).name
    try:
        dry_msg = git_restore_checkpoint(fname, dry_run=True)
        assert "Dry-run" in dry_msg or "empty" in dry_msg
        # Note: since snapshot matches current dirty working tree, git apply --reverse --check validates patch integrity
        import subprocess
        rev_chk = subprocess.run(
            ["git", "apply", "--reverse", "--check", str(DATA_DIR / "checkpoints" / fname)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
        )
        assert rev_chk.returncode == 0, f"Patch integrity check failed: {rev_chk.stderr}"
    finally:
        cp_path = DATA_DIR / "checkpoints" / fname
        if cp_path.exists():
            cp_path.unlink()

    full_names = {getattr(t, "name", str(t)) for t in _get_tools()}
    curated_names = {getattr(t, "name", str(t)) for t in _get_curated_core_tools()}
    expected = {
        "mcp_list_servers",
        "mcp_discover_tools",
        "mcp_call_tool",
        "register_lifecycle_hook",
        "run_workflow_script",
        "browser_open_session",
        "browser_session_act",
        "browser_close_session",
        "inspect_subagent_workspace_diff",
        "merge_subagent_workspace",
        "git_restore_checkpoint",
    }
    assert expected.issubset(full_names)
    assert expected.issubset(curated_names)

    agent = get_code_agent()
    assert agent is not None
    help_res = dispatch_slash_command("/help")
    for cmd in ("/agent", "/workflow", "/mcp", "/hook", "/cron"):
        assert cmd in help_res["response"]


def test_bidirectional_mcp_server_and_diagnostics():
    from friday.executor.tools.engineering import find_symbol_references, run_diagnostics
    from friday.integrations.mcp_server import handle_jsonrpc_message

    init_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp["result"]["serverInfo"]["name"] == "friday-mcp-server"

    tools_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    names = [t["name"] for t in tools_resp["result"]["tools"]]
    assert "find_symbol_references" in names
    assert "run_diagnostics" in names
    assert len(names) >= 105

    call_resp = handle_jsonrpc_message({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "find_symbol_references", "arguments": {"symbol_name": "run_workflow_script", "directory": "friday/executor"}},
    })
    text_out = call_resp["result"]["content"][0]["text"]
    assert "Definitions:" in text_out and "run_workflow_script" in text_out

    diag = run_diagnostics("friday/executor/tools/engineering.py")
    assert "Python syntax errors:** 0" in diag


def test_plugin_bundles_catalog_install_toggle():
    from friday.plugins import bundles as bmod

    catalog = json.loads(bmod.search_plugin_catalog(""))
    assert len(catalog) >= 5
    sec_only = json.loads(bmod.search_plugin_catalog("security"))
    assert any(c["id"] == "security-auditor" for c in sec_only)

    state_backup = bmod.PLUGINS_STATE_FILE.read_text(encoding="utf-8") if bmod.PLUGINS_STATE_FILE.exists() else None
    rule_path = PROJECT_ROOT / ".friday" / "rules" / "plugin_security-auditor.md"
    skill_dir = PROJECT_ROOT / ".friday" / "skills" / "security_audit"
    had_rule = rule_path.exists()
    had_skill = skill_dir.exists()
    try:
        inst = json.loads(bmod.install_plugin_bundle("security-auditor"))
        assert inst["status"] == "installed"
        assert inst["enabled"] is True
        listed = json.loads(bmod.list_plugin_bundles())
        assert any(b["id"] == "security-auditor" for b in listed)

        toggled = json.loads(bmod.toggle_plugin_bundle("security-auditor", enabled=False))
        assert toggled["enabled"] is False
    finally:
        shutil.rmtree(bmod.PLUGINS_ROOT / "security-auditor", ignore_errors=True)
        if not had_rule and rule_path.exists():
            rule_path.unlink()
        if not had_skill and skill_dir.exists():
            shutil.rmtree(skill_dir, ignore_errors=True)
        if state_backup is not None:
            bmod.PLUGINS_STATE_FILE.write_text(state_backup, encoding="utf-8")
        elif bmod.PLUGINS_STATE_FILE.exists():
            bmod.PLUGINS_STATE_FILE.unlink()


def test_task_tracker_focus_steps_and_clarification(tmp_path):
    from friday.executor.tools import task_tracker as tt

    orig_state_file = tt.STATE_FILE
    tt.STATE_FILE = tmp_path / "task_state.json"
    try:
        f_res = json.loads(tt.set_agent_focus("Validating Wave 2 Parity"))
        assert f_res["focus"] == "Validating Wave 2 Parity"

        s_res = json.loads(
            tt.update_task_steps(
                json.dumps([
                    {"title": "Compile frontend", "status": "done"},
                    {"title": "Run pytest suite", "status": "in_progress"},
                ])
            )
        )
        assert s_res["count"] == 2
        assert s_res["steps"][1]["status"] == "in_progress"

        q_res = json.loads(tt.ask_operator_question("Choose test runner?", '["(Recommended) pytest", "unittest"]'))
        assert q_res["question"] == "Choose test runner?"
        assert q_res["id"].startswith("q_")

        ans = tt.answer_operator_question(q_res["id"], "(Recommended) pytest")
        assert ans["answer"] == "(Recommended) pytest"

        st = tt.get_task_state()
        assert st["focus"] == "Validating Wave 2 Parity"
        assert len(st["steps"]) == 2
        assert st["pending_question"]["answer"] == "(Recommended) pytest"
    finally:
        tt.STATE_FILE = orig_state_file


def test_ide_bridge_configs_and_desktop_probe():
    from friday.integrations.ide_bridge import (
        connect_editor_configs,
        launch_desktop_app,
        list_ide_integrations,
    )

    exp_file = PROJECT_ROOT / ".friday" / "external_mcp_export.json"
    prev_exp = exp_file.read_text(encoding="utf-8") if exp_file.exists() else None
    try:
        conn = connect_editor_configs("antigravity")
        assert conn["status"] == "connected"
        assert ".friday/external_mcp_export.json" in conn["configs_written"]
        data = json.loads(exp_file.read_text(encoding="utf-8"))
        assert "friday" in data["mcpServers"]

        probe = launch_desktop_app(port=5000, dry_run=True)
        assert probe["url"] == "http://127.0.0.1:5000/"
        status = json.loads(list_ide_integrations())
        assert status["friday_mcp_endpoint"].endswith("/mcp")
    finally:
        if prev_exp is not None:
            exp_file.write_text(prev_exp, encoding="utf-8")
        elif exp_file.exists():
            exp_file.unlink()


def test_conversation_threads_and_markdown_export(tmp_path):
    from friday.memory.conversation_store import ConversationStore

    store = ConversationStore(db_path=tmp_path / "conv_threads.db")
    th = store.create_thread("Parity Upgrade Session")
    tid = th["thread_id"]
    store.record_turn(
        tid,
        "Compare Antigravity and FRIDAY",
        "| Metric | Value |\n| --- | --- |\n| Tools | 115 |",
        intent="compare",
    )

    upd = store.update_thread(tid, pinned=True, starred=True, title="Pinned Parity Audit")
    assert upd is not None and upd["pinned"] is True and upd["starred"] is True

    threads = store.list_threads()
    assert any(t["thread_id"] == tid and t["message_count"] == 2 and t["title"] == "Pinned Parity Audit" for t in threads)

    hits = store.search_history("Antigravity")
    assert len(hits) >= 1

    md = store.export_thread_markdown(tid)
    assert "Pinned Parity Audit" in md or tid in md
    assert "Compare Antigravity and FRIDAY" in md


def test_preferred_model_pinning_and_subagent_switch():
    from friday.executor.unlimited import UnlimitedEndpoint, _rank_endpoints

    eps = [
        UnlimitedEndpoint("google", "gemini-2.5-flash", max_output_tokens=65536),
        UnlimitedEndpoint("groq", "qwen/qwen3.8-27b", max_output_tokens=16384),
        UnlimitedEndpoint("ollama", "deepseek-r1:latest", is_local=True, max_output_tokens=-1),
    ]
    ranked_ollama = _rank_endpoints(eps, approx_chars=500, preferred_model="ollama")
    assert ranked_ollama[0].provider == "ollama"

    ranked_groq = _rank_endpoints(eps, approx_chars=500, preferred_model="qwen3.8")
    assert ranked_groq[0].provider == "groq"


def test_wave2_tool_count_and_fastapi_routes():
    from fastapi.testclient import TestClient
    from friday.server import app

    full_names = {getattr(t, "name", str(t)) for t in _get_tools()}
    curated_names = {getattr(t, "name", str(t)) for t in _get_curated_core_tools()}
    wave2_tools = {
        "search_plugin_catalog",
        "install_plugin_bundle",
        "list_plugin_bundles",
        "toggle_plugin_bundle",
        "set_agent_focus",
        "update_task_steps",
        "ask_operator_question",
        "list_ide_integrations",
        "connect_external_ide",
        "switch_subagent_model",
    }
    assert wave2_tools.issubset(full_names)
    assert wave2_tools.issubset(curated_names)
    assert len(full_names) >= 115

    client = TestClient(app)
    inv = client.get("/api/tools/inventory").json()
    assert inv["count"] >= 115

    grep_r = client.post("/api/workspace/grep", json={"pattern": "set_agent_focus", "directory": "friday/executor/tools", "file_glob": "*.py"})
    assert grep_r.status_code == 200 and len(grep_r.json()["hits"]) >= 1

    out_r = client.get("/api/workspace/outline", params={"path": "friday/executor/tools/task_tracker.py"})
    assert out_r.status_code == 200 and len(out_r.json()["symbols"]) >= 3

    diag_r = client.post("/api/workspace/diagnostics", json={"target_path": "friday/executor/tools/task_tracker.py"})
    assert diag_r.status_code == 200 and "Python syntax errors:** 0" in diag_r.json()["report"]

    fdiff_r = client.get("/api/workspace/file-diff")
    assert fdiff_r.status_code == 200 and "files" in fdiff_r.json()

    plug_r = client.get("/api/plugins")
    assert plug_r.status_code == 200 and len(plug_r.json()["catalog"]) >= 5

    ide_r = client.get("/api/ide/status")
    assert ide_r.status_code == 200 and "desktop_window" in ide_r.json()

    t_r = client.get("/api/task/state")
    assert t_r.status_code == 200 and "focus" in t_r.json()

    th_r = client.get("/api/conversations/threads")
    assert th_r.status_code == 200 and "threads" in th_r.json()


def test_wave3_mcp_prompts_swarm_batch_resilience_and_file_crud(tmp_path):
    from fastapi.testclient import TestClient
    from friday.integrations.mcp_server import handle_jsonrpc_message
    from friday.memory.conversation_store import ConversationStore
    from friday.executor.unlimited import probe_unlimited_endpoints
    from friday.plugins import bundles as bmod
    from friday.server import app

    # 1. MCP Prompts (prompts/list + prompts/get)
    init_r = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 10, "method": "initialize", "params": {}})
    assert "prompts" in init_r["result"]["capabilities"]
    plist = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 11, "method": "prompts/list", "params": {}})
    pnames = [p["name"] for p in plist["result"]["prompts"]]
    assert "unlimited_app_build" in pnames and "parallel_swarm_audit" in pnames
    pget = handle_jsonrpc_message({
        "jsonrpc": "2.0",
        "id": 12,
        "method": "prompts/get",
        "params": {"name": "unlimited_app_build", "arguments": {"spec": "Telemetry HUD"}},
    })
    assert "Telemetry HUD" in pget["result"]["messages"][0]["content"]["text"]

    # 2. ConversationStore thread deletion
    cstore = ConversationStore(db_path=tmp_path / "conv_del.db")
    t_obj = cstore.create_thread("Temporary Delete Thread")
    cstore.record_turn(t_obj["thread_id"], "ping", "pong")
    assert cstore.delete_thread(t_obj["thread_id"]) is True
    assert not any(t["thread_id"] == t_obj["thread_id"] for t in cstore.list_threads(include_archived=True))

    # 3. Mesh Latency Probe & 118+ Tools
    probe_list = probe_unlimited_endpoints()
    assert isinstance(probe_list, list)

    full_names = {getattr(t, "name", str(t)) for t in _get_tools()}
    curated_names = {getattr(t, "name", str(t)) for t in _get_curated_core_tools()}
    for tname in ("spawn_swarm_batch", "monitor_swarm_health", "uninstall_plugin_bundle"):
        assert tname in full_names
        assert tname in curated_names
    assert len(full_names) >= 118

    # 4. Uninstall Plugin Bundle safety roundtrip
    state_bak = bmod.PLUGINS_STATE_FILE.read_text(encoding="utf-8") if bmod.PLUGINS_STATE_FILE.exists() else None
    try:
        bmod.install_plugin_bundle("friday-self-mcp")
        un = json.loads(bmod.uninstall_plugin_bundle("friday-self-mcp"))
        assert un["uninstalled"] is True
    finally:
        if state_bak is not None:
            bmod.PLUGINS_STATE_FILE.write_text(state_bak, encoding="utf-8")
        elif bmod.PLUGINS_STATE_FILE.exists():
            bmod.PLUGINS_STATE_FILE.unlink()

    # 5. Wave 3 HTTP routes & safe workspace file create/delete roundtrip
    client = TestClient(app)
    assert client.get("/api/tools/inventory").json()["count"] >= 118
    insp = client.get("/api/mcp/inspect").json()
    assert insp["tools_count"] >= 118 and len(insp["prompts"]) >= 3
    rsrc = client.get("/api/rules/sources").json()
    assert any(".friday/rules" in s["path"] for s in rsrc["sources"])
    res_sla = client.get("/api/system/resilience").json()
    assert res_sla["sqlite_integrity"] == "ok" and res_sla["disk_free_gb"] > 0
    heal = client.post("/api/system/self-heal-check").json()
    assert heal["status"] == "verified"
    probe_http = client.post("/api/unlimited/probe").json()
    assert "endpoints" in probe_http
    s_health = client.get("/api/subagents/health").json()
    assert "running_count" in s_health

    tmp_ws_rel = "data/_pytest_wave3_temp.py"
    try:
        cr = client.post("/api/workspace/file/create", json={"path": tmp_ws_rel, "content": "x = 42\n"})
        assert cr.status_code == 200 and cr.json()["status"] == "created"
        dl = client.delete("/api/workspace/file", params={"path": tmp_ws_rel})
        assert dl.status_code == 200 and dl.json()["status"] == "deleted"
    finally:
        p = PROJECT_ROOT / tmp_ws_rel
        if p.exists():
            p.unlink()



