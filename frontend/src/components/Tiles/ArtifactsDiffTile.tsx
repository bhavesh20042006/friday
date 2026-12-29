import React, { useEffect, useState } from 'react';
import {
  FileCode2,
  GitBranch,
  Wrench,
  RefreshCw,
  CheckCheck,
  Copy,
  Image as ImageIcon,
  FileText,
  Search,
  Users,
  Gamepad2,
  Play,
  Square,
  ExternalLink,
  Plus,
  Monitor,
  Smartphone,
  Tablet,
  ShieldCheck,
  Clock,
  Activity,
  X,
  Trash2,
  Download,
  BookmarkCheck,
  Terminal,
  Plug,
  RotateCcw,
  Cpu,
  ShieldAlert,
  Check,
  Layers,
  Sparkles,
} from 'lucide-react';
import { fridayApi } from '../../services/api';
import { useFridayStore } from '../../store/useFridayStore';
import { copyTextToClipboard } from '../../utils/clipboard';
import { MessageContent, CodeBlock } from '../Chat/MessageContent';

type SubTab = 'artifacts' | 'swarm' | 'studio' | 'ide' | 'mcp' | 'rules' | 'diff' | 'tools';

export const ArtifactsDiffTile: React.FC = () => {
  const [subTab, setSubTab] = useState<SubTab>('artifacts');
  const [artifacts, setArtifacts] = useState<any[]>([]);
  const [screenshots, setScreenshots] = useState<any[]>([]);
  const [selectedArtifact, setSelectedArtifact] = useState<{ filename: string; content: string } | null>(null);
  const [selectedShotUrl, setSelectedShotUrl] = useState<string | null>(null);
  const [diffData, setDiffData] = useState<{ status: string; diff: string; checkpoints?: any[] }>({
    status: '',
    diff: '',
    checkpoints: [],
  });
  const [checkpointLabel, setCheckpointLabel] = useState('');
  const [checkpointStatus, setCheckpointStatus] = useState('');
  const [subReplyDrafts, setSubReplyDrafts] = useState<Record<string, string>>({});
  const [toolsData, setToolsData] = useState<{ count: number; tools: { name: string; description: string }[] }>({
    count: 0,
    tools: [],
  });
  const [subagents, setSubagents] = useState<any[]>([]);
  const [swarmBoard, setSwarmBoard] = useState<any[]>([]);
  const [goals, setGoals] = useState<any[]>([]);
  const [unlimitedInfo, setUnlimitedInfo] = useState<any>(null);
  const [projects, setProjects] = useState<any[]>([]);
  const [devservers, setDevservers] = useState<any[]>([]);

  const [spawnRole, setSpawnRole] = useState('Game & App Engineer');
  const [spawnType, setSpawnType] = useState('builder');
  const [spawnWorkspaceMode, setSpawnWorkspaceMode] = useState('inherit');
  const [spawnTask, setSpawnTask] = useState('');
  const [subWsDiffModal, setSubWsDiffModal] = useState<any>(null);
  const [goalName, setGoalName] = useState('');
  const [goalObjective, setGoalObjective] = useState('');
  const [goalVerifyCmd, setGoalVerifyCmd] = useState('');

  const [buildKind, setBuildKind] = useState<'app' | 'game'>('game');
  const [buildName, setBuildName] = useState('');
  const [buildTech, setBuildTech] = useState('html5-canvas');
  const [buildDesc, setBuildDesc] = useState('');
  const [studioStatus, setStudioStatus] = useState('');
  const [upgradeTarget, setUpgradeTarget] = useState<string | null>(null);
  const [upgradeInstruction, setUpgradeInstruction] = useState('');
  const [stagedPreview, setStagedPreview] = useState<{ name: string; url: string } | null>(null);
  const [stageViewport, setStageViewport] = useState<'desktop' | 'tablet' | 'mobile'>('desktop');
  const [stageKey, setStageKey] = useState(0);
  const [codeDrawerProject, setCodeDrawerProject] = useState<string | null>(null);
  const [projectFilesMap, setProjectFilesMap] = useState<Record<string, string>>({});
  const [activeFilePath, setActiveFilePath] = useState<string>('');
  const [activeFileDraft, setActiveFileDraft] = useState<string>('');
  const [verifyReportModal, setVerifyReportModal] = useState<{ project: string; passed: boolean; report: string } | null>(null);

  const [rules, setRules] = useState<any[]>([]);
  const [skills, setSkills] = useState<any[]>([]);
  const [automations, setAutomations] = useState<any[]>([]);
  const [liveEvents, setLiveEvents] = useState<any[]>([]);
  const [ruleName, setRuleName] = useState('');
  const [ruleBody, setRuleBody] = useState('');
  const [autoName, setAutoName] = useState('');
  const [autoInterval, setAutoInterval] = useState('3600');
  const [autoCronExpr, setAutoCronExpr] = useState('');
  const [autoDirective, setAutoDirective] = useState('');

  // Workspace IDE & Terminal state
  const [wsFiles, setWsFiles] = useState<{ path: string; size: number; ext: string }[]>([]);
  const [wsFilter, setWsFilter] = useState('');
  const [wsOpenPath, setWsOpenPath] = useState('');
  const [wsDraft, setWsDraft] = useState('');
  const [wsSaveStatus, setWsSaveStatus] = useState('');
  const [termCmd, setTermCmd] = useState('pytest tests/test_engineering_tools.py -q');
  const [termOut, setTermOut] = useState('');
  const [termRunning, setTermRunning] = useState(false);

  // MCP, Lifecycle Hooks & Workflow DSL state
  const [mcpStatus, setMcpStatus] = useState<any>({ servers: [], tools: [] });
  const [mcpName, setMcpName] = useState('');
  const [mcpCmd, setMcpCmd] = useState('');
  const [mcpArgs, setMcpArgs] = useState('');
  const [hooksList, setHooksList] = useState<any[]>([]);
  const [hookEvent, setHookEvent] = useState('pre_tool');
  const [hookName, setHookName] = useState('');
  const [hookCommand, setHookCommand] = useState('');
  const [hookMatcher, setHookMatcher] = useState('*');
  const [wfDesc, setWfDesc] = useState('Parallel Workspace Audit');
  const [wfScript, setWfScript] = useState(
    `with phase("audit"):\n    files = call_tool("list_directory", directory_path="friday/executor")\n    result = {"args": args, "preview": files[:300]}`
  );
  const [wfRuns, setWfRuns] = useState<any[]>([]);
  const [wfOutput, setWfOutput] = useState('');

  const [toolFilter, setToolFilter] = useState('');
  const [loading, setLoading] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const lastLiveEvent = useFridayStore((s) => s.lastLiveEvent);

  const [spawnModel, setSpawnModel] = useState('auto');
  const [wsTabs, setWsTabs] = useState<string[]>([]);
  const [wsDrafts, setWsDrafts] = useState<Record<string, string>>({});
  const [wsSavedContents, setWsSavedContents] = useState<Record<string, string>>({});
  const [wsOutline, setWsOutline] = useState<{ name: string; line: number; end_line?: number }[]>([]);
  const [wsLeftMode, setWsLeftMode] = useState<'files' | 'search' | 'diagnostics'>('files');
  const [wsGrepQuery, setWsGrepQuery] = useState('');
  const [wsGrepGlob, setWsGrepGlob] = useState('*.py');
  const [wsGrepHits, setWsGrepHits] = useState<{ path: string; line: number; text: string }[]>([]);
  const [wsGrepRunning, setWsGrepRunning] = useState(false);
  const [wsDiagTarget, setWsDiagTarget] = useState('.');
  const [wsDiagReport, setWsDiagReport] = useState('');
  const [wsDiagRunning, setWsDiagRunning] = useState(false);
  const [pluginsData, setPluginsData] = useState<{ catalog: any[]; installed: any[] }>({ catalog: [], installed: [] });
  const [pluginFilter, setPluginFilter] = useState('');
  const [ideStatus, setIdeStatus] = useState<any>({});
  const [ideActionMsg, setIdeActionMsg] = useState('');
  const [diffFilesData, setDiffFilesData] = useState<{
    files: { status: string; path: string }[];
    diffs: Record<string, string>;
  }>({ files: [], diffs: {} });
  const [selectedDiffFile, setSelectedDiffFile] = useState<string | null>(null);
  const [diffSplitMode, setDiffSplitMode] = useState(false);
  const [forkFromId, setForkFromId] = useState('');
  const [batchRole, setBatchRole] = useState('Swarm Specialist');
  const [batchTasksText, setBatchTasksText] = useState('');
  const [meshProbe, setMeshProbe] = useState<any[]>([]);
  const [mcpInspect, setMcpInspect] = useState<{ tools_count: number; resources: any[]; prompts: any[] }>({ tools_count: 0, resources: [], prompts: [] });
  const [resilienceInfo, setResilienceInfo] = useState<any>(null);
  const [ruleSources, setRuleSources] = useState<any[]>([]);
  const [wsNewFilePath, setWsNewFilePath] = useState('');
  const [wsCursorPos, setWsCursorPos] = useState<{ line: number; col: number }>({ line: 1, col: 1 });
  const [wsGotoLine, setWsGotoLine] = useState('');
  const wsEditorRef = React.useRef<HTMLTextAreaElement>(null);
  const wsGutterRef = React.useRef<HTMLPreElement>(null);

  const loadFastData = async () => {
    const [artRes, toolsRes, subRes, projRes, goalsRes, unlRes, rulesRes, skillsRes, autoRes, evRes, mcpRes, hooksRes, wfRes, plugRes, ideRes, mcpInspRes, ruleSrcRes, resInfo] = await Promise.all([
      fridayApi.getArtifacts(),
      fridayApi.getToolsInventory(),
      fridayApi.getSubagents(),
      fridayApi.getProjects(),
      fridayApi.getGoals(),
      fridayApi.getUnlimitedStatus(),
      fridayApi.getRules(),
      fridayApi.getSkills(),
      fridayApi.getAutomations(),
      fridayApi.getRecentEvents(0),
      fridayApi.getMcpServers(),
      fridayApi.getHooks(),
      fridayApi.getWorkflowRuns(),
      fridayApi.getPlugins(),
      fridayApi.getIdeStatus(),
      fridayApi.getMcpInspect(),
      fridayApi.getRuleSources(),
      fridayApi.getSystemResilience(),
    ]);
    setArtifacts(artRes.artifacts || []);
    setScreenshots(artRes.screenshots || []);
    setToolsData(toolsRes);
    setSubagents(subRes.subagents || []);
    setSwarmBoard(subRes.board || []);
    setProjects(projRes.projects || []);
    setDevservers(projRes.devservers || []);
    setGoals(goalsRes.goals || []);
    setUnlimitedInfo(unlRes);
    setRules(rulesRes.rules || []);
    setSkills(skillsRes.skills || []);
    setAutomations(autoRes.automations || []);
    setLiveEvents((evRes.events || []).slice(-40).reverse());
    setMcpStatus(mcpRes || { servers: [], tools: [] });
    setHooksList(hooksRes.hooks || []);
    setWfRuns(wfRes.runs || []);
    setPluginsData(plugRes || { catalog: [], installed: [] });
    setIdeStatus(ideRes || {});
    setMcpInspect(mcpInspRes || { tools_count: 0, resources: [], prompts: [] });
    setRuleSources(ruleSrcRes?.sources || []);
    setResilienceInfo(resInfo || null);
    if (wsFiles.length === 0) {
      fridayApi.getWorkspaceTree().then((tr) => setWsFiles(tr.files || [])).catch(() => {});
    }
  };

  const loadData = async () => {
    setLoading(true);
    try {
      await loadFastData();
      fridayApi.getWorkspaceDiff().then(setDiffData).catch(() => {});
      fridayApi.getFileDiffs().then((fd) => {
        setDiffFilesData(fd || { files: [], diffs: {} });
        if (fd?.files?.length && !selectedDiffFile) {
          setSelectedDiffFile(fd.files[0].path);
        }
      }).catch(() => {});
    } finally {
      setLoading(false);
    }
  };

  const jumpEditorToLine = (lineNum: number) => {
    setTimeout(() => {
      const el = wsEditorRef.current;
      if (!el) return;
      const lineHeight = 16.5;
      const top = Math.max(0, (lineNum - 2) * lineHeight);
      el.scrollTop = top;
      if (wsGutterRef.current) wsGutterRef.current.scrollTop = top;
      el.focus();
    }, 30);
  };

  const openWorkspaceFile = async (filePath: string, jumpLine?: number) => {
    if (wsDrafts[filePath] !== undefined) {
      setWsOpenPath(filePath);
      setWsDraft(wsDrafts[filePath]);
      setWsSaveStatus('');
      fridayApi.getFileOutline(filePath).then((o) => setWsOutline(o.symbols || [])).catch(() => setWsOutline([]));
      if (jumpLine) jumpEditorToLine(jumpLine);
      return;
    }
    const [res, outlineRes] = await Promise.all([
      fridayApi.readWorkspaceFile(filePath),
      fridayApi.getFileOutline(filePath),
    ]);
    if (res) {
      setWsTabs((prev) => (prev.includes(res.path) ? prev : [...prev, res.path]));
      setWsDrafts((prev) => ({ ...prev, [res.path]: res.content }));
      setWsSavedContents((prev) => ({ ...prev, [res.path]: res.content }));
      setWsOpenPath(res.path);
      setWsDraft(res.content);
      setWsOutline(outlineRes?.symbols || []);
      setWsSaveStatus('');
      if (jumpLine) jumpEditorToLine(jumpLine);
    }
  };

  const saveCurrentWorkspaceFile = async () => {
    if (!wsOpenPath) return;
    try {
      const res = await fridayApi.writeWorkspaceFile(wsOpenPath, wsDraft);
      setWsSavedContents((prev) => ({ ...prev, [wsOpenPath]: wsDraft }));
      setWsDrafts((prev) => ({ ...prev, [wsOpenPath]: wsDraft }));
      setWsSaveStatus(`Saved ${res.path}`);
      fridayApi.getFileOutline(wsOpenPath).then((o) => setWsOutline(o.symbols || [])).catch(() => {});
    } catch (err: any) {
      setWsSaveStatus(err?.response?.data?.error || err?.message || 'Save error');
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!lastLiveEvent) return;
    setLiveEvents((prev) => [lastLiveEvent, ...prev.filter((e) => e.id !== lastLiveEvent.id)].slice(0, 40));
    loadFastData();
  }, [lastLiveEvent?.id]);

  const openArtifact = async (filename: string) => {
    setSelectedShotUrl(null);
    const data = await fridayApi.readArtifact(filename);
    if (data) setSelectedArtifact(data);
  };

  const handleCopy = async (key: string, text: string) => {
    const ok = await copyTextToClipboard(text);
    if (ok) {
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2000);
    }
  };

  const handleSpawnSubagent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!spawnTask.trim()) return;
    await apiClientSpawnHelper();
  };

  const apiClientSpawnHelper = async () => {
    await fridayApi.spawnSubagent(
      spawnRole,
      spawnTask,
      spawnType,
      0,
      spawnWorkspaceMode,
      spawnModel === 'auto' ? '' : spawnModel,
      forkFromId
    );
    setSpawnTask('');
    setForkFromId('');
    await loadData();
  };

  const handleLaunchGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalObjective.trim()) return;
    await fridayApi.launchGoal(goalName.trim() || 'Unlimited Goal', goalObjective, goalVerifyCmd.trim(), 0);
    setGoalName('');
    setGoalObjective('');
    setGoalVerifyCmd('');
    await loadData();
  };

  const handleUpgradeProject = async (projectName: string) => {
    if (!upgradeInstruction.trim()) return;
    setStudioStatus(`Upgrading '${projectName}' in Unlimited Mode...`);
    try {
      await fridayApi.upgradeProject(projectName, upgradeInstruction);
      setStudioStatus(`Upgraded '${projectName}' & re-verified!`);
      setUpgradeTarget(null);
      setUpgradeInstruction('');
      await loadData();
    } catch (err: any) {
      setStudioStatus(`Upgrade error: ${err?.message || 'Failed'}`);
    }
  };

  const handleBuildWithSquad = async () => {
    if (!buildName.trim() || !buildDesc.trim()) return;
    setStudioStatus(`Dispatching 3-Agent Unlimited Squad (Architect -> Builder -> QA Verifier) for '${buildName}'...`);
    try {
      const res = await fridayApi.buildProjectWithSquad(buildKind, buildName, buildDesc, buildTech);
      setStudioStatus(res?.report ? `Squad built & verified '${buildName}'!` : 'Squad build finished.');
      setBuildName('');
      setBuildDesc('');
      await loadData();
    } catch (err: any) {
      setStudioStatus(`Squad build error: ${err?.message || 'Failed'}`);
    }
  };

  const openCodeDrawer = async (projectName: string) => {
    if (codeDrawerProject === projectName) {
      setCodeDrawerProject(null);
      return;
    }
    const res = await fridayApi.readProjectFiles(projectName);
    if (res && res.files) {
      const names = Object.keys(res.files);
      setProjectFilesMap(res.files);
      setCodeDrawerProject(projectName);
      const first = names[0] || '';
      setActiveFilePath(first);
      setActiveFileDraft(first ? res.files[first] || '' : '');
    }
  };

  const handleSaveProjectFile = async () => {
    if (!codeDrawerProject || !activeFilePath) return;
    setStudioStatus(`Saving ${codeDrawerProject}/${activeFilePath}...`);
    const res = await fridayApi.saveProjectFile(codeDrawerProject, activeFilePath, activeFileDraft);
    setProjectFilesMap((prev) => ({ ...prev, [activeFilePath]: activeFileDraft }));
    setStudioStatus(res?.rebuild_log ? `Saved & rebuilt (${res.rebuild_log.slice(0, 80)})` : `Saved ${activeFilePath}`);
    setStageKey((k) => k + 1);
    await loadData();
  };

  const handleVerifyProject = async (projectName: string) => {
    setStudioStatus(`Running headless Chromium QA verification on '${projectName}'...`);
    try {
      const res = await fridayApi.verifyProjectLive(projectName);
      setVerifyReportModal(res);
      setStudioStatus(res.passed ? `Chromium QA PASSED for '${projectName}'` : `Chromium QA flagged issues on '${projectName}'`);
      await loadData();
    } catch (err: any) {
      setStudioStatus(`Verification failed: ${err?.message || 'Error'}`);
    }
  };

  const handleBuildProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!buildName.trim() || !buildDesc.trim()) return;
    setStudioStatus(`Synthesizing & verifying ${buildKind} '${buildName}'...`);
    try {
      const res = await fridayApi.buildProject(buildKind, buildName, buildDesc, buildTech);
      setStudioStatus(res?.report ? `Built '${buildName}' successfully!` : 'Build finished.');
      setBuildName('');
      setBuildDesc('');
      await loadData();
    } catch (err: any) {
      setStudioStatus(`Build error: ${err?.message || 'Failed'}`);
    }
  };

  const handleSaveRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ruleName.trim() || !ruleBody.trim()) return;
    await fridayApi.saveRule(ruleName.trim(), ruleBody.trim());
    setRuleName('');
    setRuleBody('');
    await loadData();
  };

  const handleScheduleAutomation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!autoDirective.trim()) return;
    await fridayApi.scheduleAutomation(
      autoName.trim() || 'Autonomous Cron',
      autoDirective.trim(),
      Math.max(10, Number(autoInterval) || 3600),
      autoCronExpr.trim()
    );
    setAutoName('');
    setAutoDirective('');
    setAutoCronExpr('');
    await loadData();
  };

  const filteredTools = toolsData.tools.filter(
    (t) =>
      t.name.toLowerCase().includes(toolFilter.toLowerCase()) ||
      t.description.toLowerCase().includes(toolFilter.toLowerCase())
  );

  return (
    <div className="h-full flex flex-col glass-panel rounded-2xl border border-teal-glow/20 overflow-hidden font-mono text-slate-200">
      {/* Header Bar */}
      <div className="px-4 py-3 border-b border-teal-glow/15 flex items-center justify-between bg-slate-950/60 select-none overflow-x-auto">
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setSubTab('artifacts')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'artifacts'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>ARTIFACTS ({artifacts.length + screenshots.length})</span>
          </button>
          <button
            onClick={() => setSubTab('swarm')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'swarm'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Users className="w-3.5 h-3.5" />
            <span>SUBAGENTS ({subagents.length})</span>
          </button>
          <button
            onClick={() => setSubTab('studio')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'studio'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Gamepad2 className="w-3.5 h-3.5" />
            <span>APPS & GAMES ({projects.length})</span>
          </button>
          <button
            onClick={() => setSubTab('ide')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'ide'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Terminal className="w-3.5 h-3.5" />
            <span>WORKSPACE IDE</span>
          </button>
          <button
            onClick={() => setSubTab('mcp')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'mcp'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Plug className="w-3.5 h-3.5" />
            <span>MCP & WORKFLOWS</span>
          </button>
          <button
            onClick={() => setSubTab('rules')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'rules'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>RULES & CRON ({rules.length + automations.length})</span>
          </button>
          <button
            onClick={() => setSubTab('diff')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'diff'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <GitBranch className="w-3.5 h-3.5" />
            <span>GIT DIFF REVIEW</span>
          </button>
          <button
            onClick={() => setSubTab('tools')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all whitespace-nowrap ${
              subTab === 'tools'
                ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Wrench className="w-3.5 h-3.5" />
            <span>TOOL ARSENAL ({toolsData.count})</span>
          </button>
        </div>

        <button
          onClick={loadData}
          className="flex items-center space-x-1.5 px-2.5 py-1 rounded-lg bg-slate-900 border border-teal-glow/20 text-[10px] text-teal-300 hover:border-teal-glow/50 flex-shrink-0 ml-2"
        >
          <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
          <span>REFRESH</span>
        </button>
      </div>

      {/* Content Body */}
      <div className="flex-1 min-h-0 overflow-hidden p-4">
        {subTab === 'artifacts' && (
          <div className="h-full grid grid-cols-12 gap-4 min-h-0">
            <div className="col-span-12 lg:col-span-4 overflow-y-auto space-y-2 pr-1">
              {artifacts.length === 0 && screenshots.length === 0 && (
                <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-[11px] text-slate-400">
                  No engineering artifacts or verification reports recorded yet. Ask FRIDAY to run a verification check, build an app/game, or audit a live page.
                </div>
              )}
              {artifacts.map((art) => (
                <button
                  key={art.filename}
                  onClick={() => openArtifact(art.filename)}
                  className={`w-full text-left p-3 rounded-xl border transition-all ${
                    selectedArtifact?.filename === art.filename
                      ? 'bg-teal-950/60 border-teal-glow/50'
                      : 'bg-slate-900/70 border-slate-800 hover:border-teal-glow/30'
                  }`}
                >
                  <div className="flex items-center justify-between text-[9px] mb-1">
                    <span className="px-1.5 py-0.5 rounded bg-teal-500/15 text-teal-300 uppercase font-bold">
                      {art.type || 'artifact'}
                    </span>
                    <span className="text-emerald-400 font-bold uppercase">{art.status || 'ready'}</span>
                  </div>
                  <div className="text-[11px] font-bold text-slate-100 truncate">{art.filename}</div>
                  <div className="text-[10px] text-slate-400 truncate mt-0.5">{art.summary}</div>
                </button>
              ))}
              {screenshots.map((shot) => (
                <button
                  key={shot.filename}
                  onClick={() => {
                    setSelectedArtifact(null);
                    setSelectedShotUrl(shot.url);
                  }}
                  className={`w-full text-left p-3 rounded-xl border transition-all ${
                    selectedShotUrl === shot.url
                      ? 'bg-teal-950/60 border-teal-glow/50'
                      : 'bg-slate-900/70 border-slate-800 hover:border-teal-glow/30'
                  }`}
                >
                  <div className="flex items-center space-x-1.5 text-[9px] text-blue-300 font-bold uppercase mb-1">
                    <ImageIcon className="w-3 h-3" />
                    <span>screenshot</span>
                  </div>
                  <div className="text-[11px] font-bold text-slate-100 truncate">{shot.filename}</div>
                  <div className="text-[10px] text-slate-400 truncate mt-0.5">{shot.summary}</div>
                </button>
              ))}
            </div>

            <div className="col-span-12 lg:col-span-8 overflow-y-auto rounded-xl bg-slate-950/75 border border-teal-glow/15 p-4 select-text">
              {selectedArtifact ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between border-b border-teal-glow/15 pb-2 select-none">
                    <span className="text-xs font-bold text-teal-glow flex items-center space-x-1.5">
                      <FileCode2 className="w-4 h-4" />
                      <span>{selectedArtifact.filename}</span>
                    </span>
                    <button
                      onClick={() => handleCopy('art', selectedArtifact.content)}
                      className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-slate-800 hover:bg-teal-500/20 text-[10px] text-slate-200"
                    >
                      {copiedKey === 'art' ? <CheckCheck className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      <span>{copiedKey === 'art' ? 'Copied!' : 'Copy Markdown'}</span>
                    </button>
                  </div>
                  <MessageContent content={selectedArtifact.content} className="text-[12px]" />
                </div>
              ) : selectedShotUrl ? (
                <div className="space-y-2">
                  <div className="text-xs font-bold text-teal-glow">Visual Audit Capture</div>
                  <img src={selectedShotUrl} alt="Browser Capture" className="w-full rounded-lg border border-teal-glow/20" />
                </div>
              ) : (
                <div className="h-full flex items-center justify-center text-[11px] text-slate-500">
                  Select an artifact, verification report, or browser screenshot on the left to inspect.
                </div>
              )}
            </div>
          </div>
        )}

        {subTab === 'swarm' && (
          <div className="h-full grid grid-cols-12 gap-4 min-h-0">
            <div className="col-span-12 lg:col-span-5 flex flex-col space-y-3 min-h-0 overflow-y-auto pr-1">
              <div className="px-3 py-2 rounded-xl bg-emerald-950/30 border border-emerald-500/30 text-[10px] flex items-center justify-between">
                <span className="font-bold text-emerald-300">UNLIMITED ENGINE ACTIVE (∞ TOKENS / STEPS)</span>
                <span className="text-slate-400">
                  {unlimitedInfo?.endpoints ? `${unlimitedInfo.endpoints.length} endpoints` : 'Auto-Stitch'}
                </span>
              </div>

              <form onSubmit={handleSpawnSubagent} className="p-3 rounded-xl bg-slate-900/70 border border-teal-glow/20 space-y-2">
                <div className="text-[11px] font-bold text-teal-glow flex items-center space-x-1.5">
                  <Plus className="w-3.5 h-3.5" />
                  <span>LAUNCH UNLIMITED SUBAGENT (0-CAP)</span>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  <input
                    value={spawnRole}
                    onChange={(e) => setSpawnRole(e.target.value)}
                    placeholder="Role Title"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  />
                  <select
                    value={spawnType}
                    onChange={(e) => setSpawnType(e.target.value)}
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  >
                    <option value="builder">Full Builder</option>
                    <option value="app_builder">App Builder</option>
                    <option value="game_engineer">Game Engineer</option>
                    <option value="qa_auditor">QA Browser Auditor</option>
                    <option value="architect">Lead Architect</option>
                    <option value="researcher">Researcher</option>
                  </select>
                  <select
                    value={spawnWorkspaceMode}
                    onChange={(e) => setSpawnWorkspaceMode(e.target.value)}
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  >
                    <option value="inherit">WS: Inherit</option>
                    <option value="isolated">WS: Isolated</option>
                    <option value="branch">WS: Branch</option>
                  </select>
                  <select
                    value={spawnModel}
                    onChange={(e) => setSpawnModel(e.target.value)}
                    title="Pin worker model"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px] text-cyan-300"
                  >
                    <option value="auto">Model: Auto</option>
                    <option value="gemini">Model: Gemini</option>
                    <option value="ollama">Model: Local Ollama</option>
                    <option value="groq">Model: Groq</option>
                    <option value="claude">Model: Claude</option>
                  </select>
                </div>
                <div className="flex items-center space-x-2 text-[10px]">
                  <span className="text-slate-400">Fork context:</span>
                  <select
                    value={forkFromId}
                    onChange={(e) => setForkFromId(e.target.value)}
                    className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-2 py-1 text-[10px] text-slate-300"
                  >
                    <option value="">Fresh worker (no fork)</option>
                    {subagents.slice(0, 12).map((s) => (
                      <option key={s.subagent_id} value={s.subagent_id}>
                        Fork from {s.role} ({s.subagent_id})
                      </option>
                    ))}
                  </select>
                </div>
                <textarea
                  value={spawnTask}
                  onChange={(e) => setSpawnTask(e.target.value)}
                  rows={2}
                  placeholder="Describe the task for this unlimited subagent..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <button
                  type="submit"
                  className="w-full py-1.5 rounded-lg bg-teal-500/20 hover:bg-teal-500/30 border border-teal-glow/40 text-teal-glow font-bold text-[11px]"
                >
                  SPAWN UNLIMITED SUBAGENT
                </button>
              </form>

              {/* Sharded Parallel Swarm Batch & Live Mesh Latency Telemetry */}
              <div className="p-3 rounded-xl bg-slate-900/70 border border-indigo-500/25 space-y-2">
                <div className="flex items-center justify-between text-[10.5px] font-bold text-indigo-300">
                  <span>PARALLEL BATCH FAN-OUT & MESH PROBE</span>
                  <div className="flex space-x-1">
                    <button
                      type="button"
                      onClick={async () => {
                        const res = await fridayApi.probeUnlimitedMesh();
                        setMeshProbe(res.endpoints || []);
                      }}
                      className="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-[9px]"
                    >
                      PROBE MESH
                    </button>
                    <button
                      type="button"
                      onClick={async () => { await fridayApi.getSwarmHealth(); await loadData(); }}
                      className="px-2 py-0.5 rounded bg-amber-500/20 border border-amber-400/40 text-amber-300 text-[9px]"
                    >
                      RECONCILE
                    </button>
                  </div>
                </div>
                <div className="flex space-x-1.5">
                  <input
                    value={batchRole}
                    onChange={(e) => setBatchRole(e.target.value)}
                    placeholder="Cohort role prefix..."
                    className="flex-1 bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                  />
                  <button
                    type="button"
                    onClick={async () => {
                      const items = batchTasksText.split('\n').map((s) => s.trim()).filter(Boolean);
                      if (items.length === 0) return;
                      await fridayApi.spawnSubagentBatch(batchRole, items, spawnType, spawnWorkspaceMode, spawnModel === 'auto' ? '' : spawnModel);
                      setBatchTasksText('');
                      await loadData();
                    }}
                    className="px-3 py-1 rounded bg-indigo-500/20 border border-indigo-400/40 text-indigo-300 font-bold text-[10px]"
                  >
                    SPAWN BATCH
                  </button>
                </div>
                <textarea
                  value={batchTasksText}
                  onChange={(e) => setBatchTasksText(e.target.value)}
                  rows={2}
                  placeholder="One slice task per line to spawn parallel isolated workers..."
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                />
                {(meshProbe.length > 0 || (unlimitedInfo?.endpoints || []).length > 0) && (
                  <div className="grid grid-cols-1 gap-1 max-h-24 overflow-y-auto">
                    {(meshProbe.length > 0 ? meshProbe : unlimitedInfo.endpoints).map((ep: any, idx: number) => (
                      <div key={idx} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 text-[9px] flex items-center justify-between">
                        <span className="text-slate-200">{ep.provider}/{ep.model_id}</span>
                        <span className={ep.ready === false ? 'text-amber-300' : 'text-emerald-300'}>
                          {ep.latency_ms ? `${ep.latency_ms}ms` : ep.ready === false ? 'cooldown' : 'ready'} • {ep.max_output_tokens} tok
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <form onSubmit={handleLaunchGoal} className="p-3 rounded-xl bg-slate-900/70 border border-cyan-500/25 space-y-2">
                <div className="text-[11px] font-bold text-cyan-300 flex items-center justify-between">
                  <span>UNLIMITED GOAL DAEMON (CONTINUOUS ∞)</span>
                  <span className="text-[9px] text-slate-400">{goals.filter((g) => g.status === 'running').length} active</span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    value={goalName}
                    onChange={(e) => setGoalName(e.target.value)}
                    placeholder="Goal Name"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                  />
                  <input
                    value={goalVerifyCmd}
                    onChange={(e) => setGoalVerifyCmd(e.target.value)}
                    placeholder="Optional verify cmd (pytest)"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                  />
                </div>
                <textarea
                  value={goalObjective}
                  onChange={(e) => setGoalObjective(e.target.value)}
                  rows={2}
                  placeholder="Long-horizon goal to run in continuous self-healing cycles until verified..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <button
                  type="submit"
                  className="w-full py-1.5 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/40 text-cyan-300 font-bold text-[11px]"
                >
                  START UNLIMITED GOAL LOOP
                </button>
                {goals.slice(0, 5).map((g) => (
                  <div key={g.goal_id} className="p-2 rounded-lg bg-slate-950 border border-slate-800 text-[10px] space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-cyan-300">{g.goal_name} ({g.goal_id})</span>
                      <span className="text-[9px] text-emerald-300">
                        {g.status} • cycle {g.cycles_completed || 0}
                      </span>
                    </div>
                    {g.status === 'running' && (
                      <button
                        type="button"
                        onClick={async () => { await fridayApi.stopGoal(g.goal_id); await loadData(); }}
                        className="text-[9px] px-2 py-0.5 rounded bg-red-900/40 border border-red-500/30 text-red-300"
                      >
                        Stop Goal
                      </button>
                    )}
                  </div>
                ))}
              </form>

              <div className="space-y-2">
                {subagents.map((sub) => (
                  <div key={sub.subagent_id} className="p-3 rounded-xl bg-slate-900/70 border border-slate-800 space-y-1 select-text">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-bold text-teal-glow">{sub.role} ({sub.subagent_id})</span>
                      <span className={`px-1.5 py-0.5 rounded uppercase font-bold text-[9px] ${
                        sub.status === 'completed' ? 'bg-emerald-500/20 text-emerald-300' :
                        sub.status === 'running' ? 'bg-amber-500/20 text-amber-300' : 'bg-red-500/20 text-red-300'
                      }`}>
                        {sub.status} {sub.duration_sec ? `(${sub.duration_sec}s)` : ''}
                      </span>
                    </div>
                    <div className="text-[10px] text-slate-300">{sub.task_preview}</div>
                    {sub.result_preview && (
                      <div className="text-[10px] text-emerald-300/80 bg-slate-950/70 p-2 rounded border border-slate-800">
                        {sub.result_preview}
                      </div>
                    )}
                    <div className="flex items-center justify-between gap-2 text-[10px]">
                      <span className="font-mono text-slate-400">
                        Model: <strong className="text-cyan-300">{sub.pinned_model || 'auto'}</strong>
                        {sub.workspace_mode ? ` • WS: ${sub.workspace_mode}` : ''}
                      </span>
                      <select
                        value={sub.pinned_model || 'auto'}
                        onChange={async (e) => {
                          const m = e.target.value === 'auto' ? '' : e.target.value;
                          await fridayApi.switchSubagentModel(sub.subagent_id, m);
                          await loadData();
                        }}
                        className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 text-[9px] text-cyan-300"
                      >
                        <option value="auto">Switch: Auto</option>
                        <option value="gemini">Pin: Gemini</option>
                        <option value="ollama">Pin: Ollama</option>
                        <option value="groq">Pin: Groq</option>
                        <option value="claude">Pin: Claude</option>
                      </select>
                    </div>
                    {sub.status === 'running' ? (
                      <button
                        onClick={async () => { await fridayApi.killSubagent(sub.subagent_id); await loadData(); }}
                        className="text-[9px] px-2 py-0.5 rounded bg-red-900/40 border border-red-500/30 text-red-300"
                      >
                        Kill Subagent
                      </button>
                    ) : (
                      <div className="flex space-x-1.5 pt-1 flex-wrap gap-1">
                        <input
                          value={subReplyDrafts[sub.subagent_id] || ''}
                          onChange={(e) => setSubReplyDrafts((prev) => ({ ...prev, [sub.subagent_id]: e.target.value }))}
                          placeholder={`Follow-up for ${sub.subagent_id}...`}
                          className="flex-1 bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                        />
                        <button
                          onClick={async () => {
                            const msg = (subReplyDrafts[sub.subagent_id] || '').trim();
                            if (!msg) return;
                            setSubReplyDrafts((prev) => ({ ...prev, [sub.subagent_id]: '' }));
                            await fridayApi.messageSubagent(sub.subagent_id, msg);
                            await loadData();
                          }}
                          className="px-2 py-1 rounded bg-teal-500/20 border border-teal-glow/40 text-teal-glow text-[9px] font-bold"
                        >
                          SEND
                        </button>
                        <button
                          onClick={async () => {
                            const d = await fridayApi.inspectSubagentWorkspaceDiff(sub.subagent_id);
                            setSubWsDiffModal(d);
                          }}
                          className="px-2 py-1 rounded bg-cyan-500/15 border border-cyan-500/35 text-cyan-300 text-[9px]"
                        >
                          DIFF
                        </button>
                        <button
                          onClick={async () => {
                            const m = await fridayApi.mergeSubagentWorkspace(sub.subagent_id, true);
                            setSubWsDiffModal(m);
                          }}
                          className="px-2 py-1 rounded bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 text-[9px]"
                        >
                          MERGE
                        </button>
                      </div>
                    )}
                  </div>
                ))}
                {subWsDiffModal && (
                  <div className="p-2.5 rounded-xl bg-slate-950 border border-cyan-500/40 text-[10px] space-y-1">
                    <div className="flex items-center justify-between text-cyan-300 font-bold">
                      <span>ISOLATED WORKSPACE RESULT</span>
                      <button onClick={() => setSubWsDiffModal(null)}><X className="w-3 h-3" /></button>
                    </div>
                    <pre className="text-[9px] text-slate-300 overflow-x-auto max-h-40 whitespace-pre-wrap">
                      {JSON.stringify(subWsDiffModal, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            </div>

            <div className="col-span-12 lg:col-span-7 overflow-y-auto rounded-xl bg-slate-950/75 border border-teal-glow/15 p-3 space-y-2 select-text">
              <div className="text-[11px] font-bold text-teal-glow border-b border-teal-glow/15 pb-1.5">
                SHARED SWARM MESSAGE BOARD
              </div>
              {swarmBoard.length === 0 && (
                <div className="text-[11px] text-slate-500 py-4">No messages posted on the Swarm Board yet.</div>
              )}
              {swarmBoard.slice().reverse().map((post) => (
                <div key={post.id} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800 text-[10px] space-y-1">
                  <div className="flex items-center justify-between text-[9px]">
                    <span className="text-teal-300 font-bold">{post.sender}</span>
                    <span className="px-1.5 py-0.2 rounded bg-slate-800 text-slate-400">{post.topic}</span>
                  </div>
                  <div className="text-slate-200 whitespace-pre-wrap">{post.message}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {subTab === 'studio' && (
          <div className="h-full grid grid-cols-12 gap-4 min-h-0">
            <div className="col-span-12 lg:col-span-5 overflow-y-auto pr-1 space-y-3">
              <form onSubmit={handleBuildProject} className="p-3 rounded-xl bg-slate-900/70 border border-teal-glow/20 space-y-2">
                <div className="text-[11px] font-bold text-teal-glow">AUTONOMOUS APP & GAME STUDIO</div>
                <div className="grid grid-cols-3 gap-2">
                  <select
                    value={buildKind}
                    onChange={(e) => {
                      const k = e.target.value as 'app' | 'game';
                      setBuildKind(k);
                      setBuildTech(k === 'game' ? 'html5-canvas' : 'react-vite');
                    }}
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  >
                    <option value="game">Game</option>
                    <option value="app">Web App</option>
                  </select>
                  <select
                    value={buildTech}
                    onChange={(e) => setBuildTech(e.target.value)}
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  >
                    {buildKind === 'game' ? (
                      <>
                        <option value="html5-canvas">HTML5 Canvas 60FPS</option>
                        <option value="threejs-3d">Three.js 3D</option>
                        <option value="pygame">Python Pygame</option>
                      </>
                    ) : (
                      <>
                        <option value="react-vite">React + Vite + TS</option>
                        <option value="html5-app">Modular HTML5</option>
                        <option value="fastapi-fullstack">FastAPI Full-Stack</option>
                      </>
                    )}
                  </select>
                  <input
                    value={buildName}
                    onChange={(e) => setBuildName(e.target.value)}
                    placeholder="project_name"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  />
                </div>
                <textarea
                  value={buildDesc}
                  onChange={(e) => setBuildDesc(e.target.value)}
                  rows={3}
                  placeholder="Describe the app or game mechanics, visuals, and features..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <button
                    type="submit"
                    className="w-full py-1.5 rounded-lg bg-teal-500/20 hover:bg-teal-500/30 border border-teal-glow/40 text-teal-glow font-bold text-[10px]"
                  >
                    BUILD, LAUNCH & VERIFY
                  </button>
                  <button
                    type="button"
                    onClick={handleBuildWithSquad}
                    className="w-full py-1.5 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/40 text-cyan-300 font-bold text-[10px]"
                  >
                    3-AGENT SQUAD BUILD
                  </button>
                </div>
                {studioStatus && <div className="text-[10px] text-emerald-300">{studioStatus}</div>}
              </form>

              <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2">
                <div className="text-[10px] font-bold text-slate-300">ACTIVE PREVIEW SERVERS ({devservers.length})</div>
                {devservers.map((srv) => (
                  <div key={srv.server_id} className="flex items-center justify-between p-2 rounded-lg bg-slate-950 border border-slate-800 text-[10px]">
                    <div>
                      <div className="font-bold text-teal-glow">{srv.project}</div>
                      <a href={srv.url} target="_blank" rel="noreferrer" className="text-blue-300 underline flex items-center space-x-1">
                        <span>{srv.url}</span>
                        <ExternalLink className="w-2.5 h-2.5" />
                      </a>
                    </div>
                    <button
                      onClick={async () => { await fridayApi.stopDevServer(srv.server_id); await loadData(); }}
                      className="flex items-center space-x-1 px-2 py-1 rounded bg-red-900/40 text-red-300 border border-red-500/30"
                    >
                      <Square className="w-2.5 h-2.5" />
                      <span>Stop</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="col-span-12 lg:col-span-7 flex flex-col space-y-3 min-h-0 overflow-hidden">
              {stagedPreview && (
                <div className="flex flex-col h-[58%] rounded-xl bg-slate-950 border border-teal-glow/40 overflow-hidden shadow-xl flex-shrink-0">
                  <div className="px-3 py-2 bg-slate-900/90 border-b border-teal-glow/20 flex items-center justify-between text-[10px]">
                    <div className="flex items-center space-x-2">
                      <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                      <span className="font-bold text-teal-glow uppercase">LIVE STAGE: {stagedPreview.name}</span>
                      <span className="text-slate-400">{stagedPreview.url}</span>
                    </div>
                    <div className="flex items-center space-x-1.5">
                      <button
                        onClick={() => setStageViewport('desktop')}
                        title="Desktop viewport"
                        className={`p-1 rounded ${stageViewport === 'desktop' ? 'bg-teal-500/25 text-teal-glow' : 'text-slate-400'}`}
                      >
                        <Monitor className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setStageViewport('tablet')}
                        title="Tablet viewport"
                        className={`p-1 rounded ${stageViewport === 'tablet' ? 'bg-teal-500/25 text-teal-glow' : 'text-slate-400'}`}
                      >
                        <Tablet className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setStageViewport('mobile')}
                        title="Mobile viewport"
                        className={`p-1 rounded ${stageViewport === 'mobile' ? 'bg-teal-500/25 text-teal-glow' : 'text-slate-400'}`}
                      >
                        <Smartphone className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setStageKey((k) => k + 1)}
                        title="Reload live app/game"
                        className="p-1 rounded bg-slate-800 text-slate-300 hover:text-teal-glow"
                      >
                        <RefreshCw className="w-3 h-3" />
                      </button>
                      <a
                        href={stagedPreview.url}
                        target="_blank"
                        rel="noreferrer"
                        className="p-1 rounded bg-slate-800 text-cyan-300 hover:text-white"
                        title="Open in new tab"
                      >
                        <ExternalLink className="w-3 h-3" />
                      </a>
                      <button
                        onClick={() => setStagedPreview(null)}
                        title="Close live stage"
                        className="p-1 rounded bg-red-950/60 text-red-300 hover:text-white"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                  <div className="flex-1 bg-black flex items-center justify-center overflow-hidden p-1">
                    <iframe
                      key={`${stagedPreview.url}-${stageKey}`}
                      src={stagedPreview.url}
                      title={`FRIDAY Live Stage - ${stagedPreview.name}`}
                      style={{
                        width: stageViewport === 'desktop' ? '100%' : stageViewport === 'tablet' ? '768px' : '390px',
                        maxWidth: '100%',
                        height: '100%',
                      }}
                      className="rounded border border-slate-800 bg-slate-950 transition-all duration-300"
                    />
                  </div>
                </div>
              )}

              <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
                {verifyReportModal && (
                  <div className="p-3 rounded-xl bg-slate-950 border border-teal-glow/30 space-y-2">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className={`font-bold ${verifyReportModal.passed ? 'text-emerald-400' : 'text-amber-300'}`}>
                        CHROMIUM VERIFY ({verifyReportModal.project}): {verifyReportModal.passed ? 'PASSED' : 'CHECK REPORT'}
                      </span>
                      <button onClick={() => setVerifyReportModal(null)} className="text-slate-400 hover:text-white">
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                    <MessageContent content={verifyReportModal.report} className="text-[11px]" />
                  </div>
                )}

                {codeDrawerProject && (
                  <div className="p-3 rounded-xl bg-slate-950 border border-cyan-500/35 space-y-2">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-bold text-cyan-300">CODE IDE: projects/{codeDrawerProject}</span>
                      <div className="flex items-center space-x-2">
                        <button
                          onClick={handleSaveProjectFile}
                          className="px-2.5 py-0.5 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 font-bold"
                        >
                          SAVE & REBUILD
                        </button>
                        <button onClick={() => setCodeDrawerProject(null)} className="text-slate-400 hover:text-white">
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {Object.keys(projectFilesMap).map((fname) => (
                        <button
                          key={fname}
                          onClick={() => {
                            setActiveFilePath(fname);
                            setActiveFileDraft(projectFilesMap[fname] || '');
                          }}
                          className={`px-2 py-0.5 rounded text-[9px] border ${
                            activeFilePath === fname
                              ? 'bg-cyan-500/25 border-cyan-400 text-cyan-200 font-bold'
                              : 'bg-slate-900 border-slate-800 text-slate-400'
                          }`}
                        >
                          {fname}
                        </button>
                      ))}
                    </div>
                    <textarea
                      value={activeFileDraft}
                      onChange={(e) => setActiveFileDraft(e.target.value)}
                      rows={10}
                      spellCheck={false}
                      className="w-full bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 text-[11px] font-mono text-emerald-300 select-text"
                    />
                  </div>
                )}

                {projects.length === 0 && (
                  <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-[11px] text-slate-400">
                    No projects created in projects/ yet. Build an app or game on the left or run `/game` or `/app` in chat.
                  </div>
                )}
                {projects.map((p) => (
                  <div key={p.name} className="p-3 rounded-xl bg-slate-900/70 border border-slate-800 space-y-1.5 select-text">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <div className="flex items-center space-x-2">
                        <span className="text-xs font-bold text-teal-glow">{p.name}</span>
                        <span className="text-[9px] px-1.5 py-0.5 rounded bg-teal-500/15 text-teal-300 uppercase">{p.kind} / {p.stack}</span>
                      </div>
                      <div className="flex items-center space-x-1.5">
                        <button
                          onClick={() => openCodeDrawer(p.name)}
                          className={`px-2 py-1 rounded border text-[10px] ${
                            codeDrawerProject === p.name
                              ? 'bg-cyan-500/25 border-cyan-400 text-cyan-200 font-bold'
                              : 'bg-slate-800 hover:bg-cyan-500/20 border-slate-700 text-slate-200'
                          }`}
                        >
                          CODE
                        </button>
                        <button
                          onClick={() => handleVerifyProject(p.name)}
                          className="px-2 py-1 rounded bg-slate-800 hover:bg-emerald-500/20 border border-slate-700 text-[10px] text-emerald-300"
                        >
                          VERIFY
                        </button>
                        <button
                          onClick={() => {
                            setUpgradeTarget(upgradeTarget === p.name ? null : p.name);
                            setUpgradeInstruction('');
                          }}
                          className="px-2 py-1 rounded bg-slate-800 hover:bg-teal-500/20 border border-slate-700 text-[10px] text-slate-200"
                        >
                          UPGRADE
                        </button>
                        {p.live_url ? (
                          <>
                            <button
                              onClick={() => setStagedPreview({ name: p.name, url: p.live_url })}
                              className="flex items-center space-x-1 px-2.5 py-1 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-[10px] font-bold"
                            >
                              <Play className="w-3 h-3" />
                              <span>PLAY / STAGE</span>
                            </button>
                            <a
                              href={p.live_url}
                              target="_blank"
                              rel="noreferrer"
                              className="flex items-center space-x-1 px-2 py-1 rounded bg-slate-800 border border-slate-700 text-cyan-300 text-[10px]"
                            >
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          </>
                        ) : (
                          <button
                            onClick={async () => {
                              const srv = await fridayApi.startDevServer(`projects/${p.name}`);
                              if (srv?.url) setStagedPreview({ name: p.name, url: srv.url });
                              await loadData();
                            }}
                            className="flex items-center space-x-1 px-2.5 py-1 rounded bg-teal-500/20 border border-teal-glow/40 text-teal-300 text-[10px] font-bold"
                          >
                            <Play className="w-3 h-3" />
                            <span>LAUNCH PREVIEW</span>
                          </button>
                        )}
                        <a
                          href={`/api/projects/${encodeURIComponent(p.name)}/export`}
                          download={`${p.name}_export.zip`}
                          title={`Download ${p.name} ZIP archive`}
                          className="flex items-center space-x-1 px-2 py-1 rounded bg-slate-800 hover:bg-blue-500/20 border border-slate-700 text-blue-300 text-[10px]"
                        >
                          <Download className="w-3 h-3" />
                          <span>ZIP</span>
                        </a>
                        <button
                          onClick={async () => {
                            if (stagedPreview?.name === p.name) setStagedPreview(null);
                            if (codeDrawerProject === p.name) setCodeDrawerProject(null);
                            await fridayApi.deleteProject(p.name);
                            await loadData();
                          }}
                          title={`Delete projects/${p.name}`}
                          className="p-1 rounded bg-slate-900 hover:bg-red-900/50 border border-slate-800 hover:border-red-500/40 text-slate-400 hover:text-red-300"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                    {upgradeTarget === p.name && (
                      <div className="flex space-x-2 pt-1">
                        <input
                          value={upgradeInstruction}
                          onChange={(e) => setUpgradeInstruction(e.target.value)}
                          placeholder={`Describe upgrades or fixes for ${p.name}...`}
                          className="flex-1 bg-slate-950 border border-teal-glow/30 rounded px-2 py-1 text-[10px]"
                        />
                        <button
                          onClick={() => handleUpgradeProject(p.name)}
                          className="px-2.5 py-1 rounded bg-teal-500/25 border border-teal-glow/40 text-teal-glow text-[10px] font-bold"
                        >
                          APPLY
                        </button>
                      </div>
                    )}
                    {p.description && <div className="text-[10px] text-slate-300">{p.description}</div>}
                    <div className="text-[9px] text-slate-400">
                      {p.file_count} files: {(p.files || []).slice(0, 8).join(', ')}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {subTab === 'ide' && (
          <div className="h-full grid grid-cols-12 gap-3 min-h-0">
            {/* Left Sidebar: Files / Repo Search / AST & TS Diagnostics */}
            <div className="col-span-12 lg:col-span-4 flex flex-col space-y-2 min-h-0">
              <div className="grid grid-cols-3 gap-1 bg-slate-900/70 p-1 rounded-xl border border-teal-glow/20 text-[10px]">
                <button
                  onClick={() => setWsLeftMode('files')}
                  className={`py-1 rounded-lg font-bold ${wsLeftMode === 'files' ? 'bg-teal-500/25 text-teal-glow' : 'text-slate-400 hover:text-slate-200'}`}
                >
                  FILES ({wsFiles.length})
                </button>
                <button
                  onClick={() => setWsLeftMode('search')}
                  className={`py-1 rounded-lg font-bold ${wsLeftMode === 'search' ? 'bg-cyan-500/25 text-cyan-300' : 'text-slate-400 hover:text-slate-200'}`}
                >
                  REPO SEARCH
                </button>
                <button
                  onClick={() => setWsLeftMode('diagnostics')}
                  className={`py-1 rounded-lg font-bold ${wsLeftMode === 'diagnostics' ? 'bg-amber-500/25 text-amber-300' : 'text-slate-400 hover:text-slate-200'}`}
                >
                  DIAGNOSTICS
                </button>
              </div>

              {wsLeftMode === 'files' && (
                <>
                  <div className="flex items-center space-x-2 bg-slate-900/70 border border-teal-glow/20 rounded-xl px-2.5 py-1.5">
                    <Search className="w-3.5 h-3.5 text-teal-glow" />
                    <input
                      value={wsFilter}
                      onChange={(e) => setWsFilter(e.target.value)}
                      placeholder="Filter workspace files..."
                      className="flex-1 bg-transparent text-[11px] text-slate-100 focus:outline-none"
                    />
                  </div>
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      if (!wsNewFilePath.trim()) return;
                      try {
                        const created = await fridayApi.createWorkspaceFile(wsNewFilePath.trim(), '');
                        setWsNewFilePath('');
                        const tr = await fridayApi.getWorkspaceTree();
                        setWsFiles(tr.files || []);
                        await openWorkspaceFile(created.path);
                      } catch (err: any) {
                        setWsSaveStatus(err?.response?.data?.error || err?.message || 'Create failed');
                      }
                    }}
                    className="flex items-center space-x-1.5"
                  >
                    <input
                      value={wsNewFilePath}
                      onChange={(e) => setWsNewFilePath(e.target.value)}
                      placeholder="New file path (e.g. scripts/helper.py)"
                      className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-2 py-1 text-[10px]"
                    />
                    <button
                      type="submit"
                      className="px-2.5 py-1 rounded-lg bg-teal-500/20 border border-teal-glow/40 text-teal-glow font-bold text-[10px]"
                    >
                      + FILE
                    </button>
                  </form>
                  <div className="flex-1 overflow-y-auto space-y-1 pr-1">
                    {wsFiles
                      .filter((f) => f.path.toLowerCase().includes(wsFilter.toLowerCase()))
                      .map((f) => {
                        const isDirty =
                          wsDrafts[f.path] !== undefined &&
                          wsDrafts[f.path] !== (wsSavedContents[f.path] ?? '');
                        return (
                          <button
                            key={f.path}
                            onClick={() => openWorkspaceFile(f.path)}
                            className={`w-full text-left px-2.5 py-1.5 rounded-lg border text-[10px] flex items-center justify-between ${
                              wsOpenPath === f.path
                                ? 'bg-teal-950/70 border-teal-glow/50 text-teal-glow font-bold'
                                : 'bg-slate-900/60 border-slate-800 text-slate-300 hover:border-teal-glow/30'
                            }`}
                          >
                            <span className="truncate">{f.path}</span>
                            {isDirty && <span className="text-amber-300 ml-1">●</span>}
                          </button>
                        );
                      })}
                  </div>
                </>
              )}

              {wsLeftMode === 'search' && (
                <div className="flex-1 flex flex-col space-y-2 min-h-0">
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      if (!wsGrepQuery.trim()) return;
                      setWsGrepRunning(true);
                      try {
                        const res = await fridayApi.grepWorkspace(wsGrepQuery.trim(), '.', wsGrepGlob.trim() || '*');
                        setWsGrepHits(res.hits || []);
                      } finally {
                        setWsGrepRunning(false);
                      }
                    }}
                    className="space-y-1.5 p-2 rounded-xl bg-slate-900/70 border border-cyan-500/20"
                  >
                    <input
                      value={wsGrepQuery}
                      onChange={(e) => setWsGrepQuery(e.target.value)}
                      placeholder="Regex or symbol search across repo..."
                      className="w-full bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                    />
                    <div className="flex space-x-1.5">
                      <input
                        value={wsGrepGlob}
                        onChange={(e) => setWsGrepGlob(e.target.value)}
                        placeholder="Glob (*.py, *.tsx)"
                        className="w-28 bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                      />
                      <button
                        type="submit"
                        disabled={wsGrepRunning}
                        className="flex-1 py-1 rounded bg-cyan-500/20 border border-cyan-400/40 text-cyan-300 font-bold text-[10px]"
                      >
                        {wsGrepRunning ? 'SEARCHING...' : 'GREP REPO'}
                      </button>
                    </div>
                  </form>
                  <div className="flex-1 overflow-y-auto space-y-1 pr-1">
                    {wsGrepHits.length === 0 && (
                      <div className="text-[10px] text-slate-500 p-2">Run a regex search to jump directly to any line.</div>
                    )}
                    {wsGrepHits.map((hit, idx) => (
                      <button
                        key={`${hit.path}-${hit.line}-${idx}`}
                        onClick={() => openWorkspaceFile(hit.path, hit.line)}
                        className="w-full text-left p-2 rounded-lg bg-slate-900/70 border border-slate-800 hover:border-cyan-400/40 space-y-0.5"
                      >
                        <div className="text-[9.5px] font-bold text-cyan-300 truncate">
                          {hit.path}:{hit.line}
                        </div>
                        <div className="text-[9px] text-slate-300 font-mono truncate">{hit.text}</div>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {wsLeftMode === 'diagnostics' && (
                <div className="flex-1 flex flex-col space-y-2 min-h-0">
                  <div className="p-2.5 rounded-xl bg-slate-900/70 border border-amber-500/25 space-y-1.5">
                    <div className="text-[10px] font-bold text-amber-300">AST / PY_COMPILE / TSC DIAGNOSTICS</div>
                    <div className="flex space-x-1.5">
                      <input
                        value={wsDiagTarget}
                        onChange={(e) => setWsDiagTarget(e.target.value)}
                        placeholder=". or friday/server.py or frontend"
                        className="flex-1 bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]"
                      />
                      <button
                        onClick={async () => {
                          setWsDiagRunning(true);
                          try {
                            const tgt = wsDiagTarget.trim() || wsOpenPath || '.';
                            const res = await fridayApi.runWorkspaceDiagnostics(tgt);
                            setWsDiagReport(res.report || 'No diagnostics output');
                          } catch (err: any) {
                            setWsDiagReport(err?.message || 'Diagnostics error');
                          } finally {
                            setWsDiagRunning(false);
                          }
                        }}
                        disabled={wsDiagRunning}
                        className="px-2.5 py-1 rounded bg-amber-500/20 border border-amber-400/40 text-amber-300 font-bold text-[10px]"
                      >
                        {wsDiagRunning ? 'CHECKING...' : 'RUN CHECK'}
                      </button>
                    </div>
                  </div>
                  <pre className="flex-1 overflow-y-auto p-2.5 rounded-xl bg-slate-950/90 border border-slate-800 text-[9.5px] font-mono text-emerald-300 whitespace-pre-wrap select-text">
                    {wsDiagReport || 'Click RUN CHECK to audit Python AST syntax & TypeScript compiler health.'}
                  </pre>
                </div>
              )}
            </div>

            {/* Right Workspace IDE Editor (Multi-tab + Gutter + Outline) + Live Terminal */}
            <div className="col-span-12 lg:col-span-8 flex flex-col space-y-2.5 min-h-0">
              <div className="flex-1 flex flex-col p-2.5 rounded-xl bg-slate-950/80 border border-teal-glow/20 space-y-2 min-h-0">
                {/* Multi-Tab File Bar */}
                {wsTabs.length > 0 && (
                  <div className="flex items-center space-x-1 overflow-x-auto pb-1 border-b border-slate-800/80">
                    {wsTabs.map((tabPath) => {
                      const base = tabPath.split(/[\\/]/).pop() || tabPath;
                      const isDirty = wsDrafts[tabPath] !== undefined && wsDrafts[tabPath] !== (wsSavedContents[tabPath] ?? '');
                      return (
                        <div
                          key={tabPath}
                          onClick={() => openWorkspaceFile(tabPath)}
                          title={tabPath}
                          className={`flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border text-[10px] cursor-pointer whitespace-nowrap ${
                            wsOpenPath === tabPath
                              ? 'bg-teal-500/20 border-teal-glow/50 text-teal-glow font-bold'
                              : 'bg-slate-900/70 border-slate-800 text-slate-400 hover:text-slate-200'
                          }`}
                        >
                          <span>{base}{isDirty ? ' *' : ''}</span>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              const remaining = wsTabs.filter((t) => t !== tabPath);
                              setWsTabs(remaining);
                              if (wsOpenPath === tabPath) {
                                const next = remaining[remaining.length - 1] || '';
                                setWsOpenPath(next);
                                setWsDraft(next ? wsDrafts[next] || '' : '');
                                if (!next) setWsOutline([]);
                              }
                            }}
                            className="hover:text-red-300"
                          >
                            <X className="w-2.5 h-2.5" />
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}

                <div className="flex items-center justify-between text-[10px] gap-2 flex-wrap">
                  <div className="flex items-center space-x-2 min-w-0">
                    <span className="font-bold text-teal-glow truncate">
                      {wsOpenPath ? `EDITOR: ${wsOpenPath}` : 'Select a workspace file or Repo Search hit'}
                    </span>
                    {wsOpenPath && (
                      <span className="text-[9px] text-slate-400 whitespace-nowrap">
                        Ln {wsCursorPos.line}, Col {wsCursorPos.col}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center space-x-1.5">
                    {wsOpenPath && (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          const ln = parseInt(wsGotoLine, 10);
                          if (ln > 0) jumpEditorToLine(ln);
                        }}
                        className="flex items-center space-x-1"
                      >
                        <input
                          value={wsGotoLine}
                          onChange={(e) => setWsGotoLine(e.target.value)}
                          placeholder=":Line"
                          className="w-12 bg-slate-900 border border-slate-800 rounded px-1.5 py-0.5 text-[9.5px] text-slate-200"
                        />
                      </form>
                    )}
                    {wsSaveStatus && <span className="text-emerald-300">{wsSaveStatus}</span>}
                    {wsOpenPath && (
                      <>
                        <button
                          onClick={saveCurrentWorkspaceFile}
                          className="px-2.5 py-1 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 font-bold"
                        >
                          SAVE & AST CHECK (Ctrl+S)
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            const target = wsOpenPath;
                            await fridayApi.deleteWorkspaceFile(target);
                            const remaining = wsTabs.filter((t) => t !== target);
                            setWsTabs(remaining);
                            const next = remaining[remaining.length - 1] || '';
                            setWsOpenPath(next);
                            setWsDraft(next ? wsDrafts[next] || '' : '');
                            setWsSaveStatus(`Deleted (backed up) ${target}`);
                            const tr = await fridayApi.getWorkspaceTree();
                            setWsFiles(tr.files || []);
                          }}
                          title="Backup & delete current workspace file"
                          className="px-2 py-1 rounded bg-red-900/30 border border-red-500/40 text-red-300 font-bold"
                        >
                          DEL
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* Editor + Line Numbers + Clickable Symbol Outline */}
                <div className="flex-1 flex gap-2 min-h-0">
                  <div className="flex-1 flex bg-slate-900/90 border border-slate-800 rounded-lg overflow-hidden min-h-0">
                    <pre
                      ref={wsGutterRef}
                      className="w-10 py-2 px-1.5 text-right text-[11px] leading-[16.5px] font-mono text-slate-600 bg-slate-950/80 border-r border-slate-800 select-none overflow-hidden flex-shrink-0"
                    >
                      {Array.from(
                        { length: Math.max(1, wsDraft.split('\n').length) },
                        (_, idx) => idx + 1
                      ).join('\n')}
                    </pre>
                    <textarea
                      ref={wsEditorRef}
                      value={wsDraft}
                      onChange={(e) => {
                        const val = e.target.value;
                        setWsDraft(val);
                        if (wsOpenPath) {
                          setWsDrafts((prev) => ({ ...prev, [wsOpenPath]: val }));
                        }
                      }}
                      onScroll={(e) => {
                        if (wsGutterRef.current) {
                          wsGutterRef.current.scrollTop = e.currentTarget.scrollTop;
                        }
                      }}
                      onKeyUp={(e) => {
                        const pos = e.currentTarget.selectionStart || 0;
                        const before = e.currentTarget.value.slice(0, pos);
                        const lines = before.split('\n');
                        setWsCursorPos({ line: lines.length, col: (lines[lines.length - 1]?.length || 0) + 1 });
                      }}
                      onClick={(e) => {
                        const pos = e.currentTarget.selectionStart || 0;
                        const before = e.currentTarget.value.slice(0, pos);
                        const lines = before.split('\n');
                        setWsCursorPos({ line: lines.length, col: (lines[lines.length - 1]?.length || 0) + 1 });
                      }}
                      onKeyDown={(e) => {
                        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
                          e.preventDefault();
                          saveCurrentWorkspaceFile();
                        } else if (e.key === 'Tab') {
                          e.preventDefault();
                          const el = e.currentTarget;
                          const start = el.selectionStart;
                          const end = el.selectionEnd;
                          const updated = wsDraft.slice(0, start) + '    ' + wsDraft.slice(end);
                          setWsDraft(updated);
                          if (wsOpenPath) setWsDrafts((prev) => ({ ...prev, [wsOpenPath]: updated }));
                          setTimeout(() => { el.selectionStart = el.selectionEnd = start + 4; }, 0);
                        }
                      }}
                      spellCheck={false}
                      placeholder="File contents appear here..."
                      className="flex-1 w-full bg-transparent p-2 text-[11px] leading-[16.5px] font-mono text-emerald-300 select-text resize-none focus:outline-none"
                    />
                  </div>

                  {wsOutline.length > 0 && (
                    <div className="w-44 hidden md:flex flex-col bg-slate-900/70 border border-slate-800 rounded-lg p-2 overflow-y-auto flex-shrink-0 space-y-1">
                      <div className="text-[9px] font-bold text-cyan-300 uppercase tracking-wider pb-1 border-b border-slate-800">
                        OUTLINE ({wsOutline.length})
                      </div>
                      {wsOutline.map((sym, idx) => (
                        <button
                          key={`${sym.name}-${sym.line}-${idx}`}
                          onClick={() => jumpEditorToLine(sym.line)}
                          className="w-full text-left px-1.5 py-1 rounded hover:bg-teal-500/15 text-[9.5px] text-slate-300 hover:text-teal-glow flex items-center justify-between"
                        >
                          <span className="truncate">{sym.name}</span>
                          <span className="text-slate-500 ml-1">:{sym.line}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="h-[32%] flex flex-col p-2.5 rounded-xl bg-slate-950/90 border border-cyan-500/25 space-y-1.5 min-h-0">
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (!termCmd.trim() || termRunning) return;
                    setTermRunning(true);
                    try {
                      const res = await fridayApi.runWorkspaceTerminal(termCmd);
                      setTermOut(res.output || '(no output)');
                    } finally {
                      setTermRunning(false);
                    }
                  }}
                  className="flex items-center space-x-2"
                >
                  <Terminal className="w-3.5 h-3.5 text-cyan-300" />
                  <input
                    value={termCmd}
                    onChange={(e) => setTermCmd(e.target.value)}
                    placeholder="Run workspace terminal command..."
                    className="flex-1 bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1 text-[11px] text-slate-100"
                  />
                  <button
                    type="submit"
                    disabled={termRunning}
                    className="px-3 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/40 text-cyan-300 font-bold text-[10px]"
                  >
                    {termRunning ? 'RUNNING...' : 'RUN'}
                  </button>
                </form>
                <pre className="flex-1 overflow-y-auto bg-black/60 rounded-lg p-2 text-[10px] text-slate-300 font-mono whitespace-pre-wrap select-text">
                  {termOut || 'Terminal ready in workspace root.'}
                </pre>
              </div>
            </div>
          </div>
        )}

        {subTab === 'mcp' && (
          <div className="h-full grid grid-cols-12 gap-4 min-h-0">
            <div className="col-span-12 lg:col-span-5 overflow-y-auto pr-1 space-y-3">
              {/* External IDE & Desktop App Bridge */}
              <div className="p-3 rounded-xl bg-slate-900/70 border border-emerald-500/25 space-y-2">
                <div className="flex items-center justify-between text-[11px] font-bold text-emerald-300">
                  <span>EXTERNAL IDE & DESKTOP BRIDGE</span>
                  <span className="text-[9px] text-slate-400">
                    VS Code: {ideStatus?.vscode_mcp_configured ? 'ON' : 'OFF'} • Cursor: {ideStatus?.cursor_mcp_configured ? 'ON' : 'OFF'}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-1.5 text-[10px]">
                  <button
                    type="button"
                    onClick={async () => {
                      const res = await fridayApi.connectIde('all');
                      setIdeActionMsg(`Synced ${(res.configs_written || []).length} IDE MCP configs`);
                      await loadFastData();
                    }}
                    className="py-1.5 px-2 rounded bg-teal-500/20 border border-teal-glow/40 text-teal-glow font-bold"
                  >
                    CONNECT VS CODE / CURSOR
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      const res = await fridayApi.launchDesktopApp(5000, false);
                      setIdeActionMsg(`${res.status}: ${res.browser} (${res.url})`);
                    }}
                    className="py-1.5 px-2 rounded bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 font-bold"
                  >
                    LAUNCH DESKTOP APP
                  </button>
                </div>
                {ideActionMsg && <div className="text-[9.5px] text-cyan-300">{ideActionMsg}</div>}
              </div>

              {/* Plugin Bundles Marketplace */}
              <div className="p-3 rounded-xl bg-slate-900/70 border border-indigo-500/25 space-y-2">
                <div className="flex items-center justify-between text-[11px] font-bold text-indigo-300">
                  <span>PLUGIN MARKETPLACE ({(pluginsData.installed || []).length} installed)</span>
                  <input
                    value={pluginFilter}
                    onChange={(e) => setPluginFilter(e.target.value)}
                    placeholder="Filter bundles..."
                    className="w-28 bg-slate-950 border border-slate-800 rounded px-2 py-0.5 text-[9.5px] font-normal text-slate-200"
                  />
                </div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                  {(pluginsData.catalog || [])
                    .filter((b: any) =>
                      !pluginFilter.trim() ||
                      `${b.name} ${b.description} ${b.bundle_id}`.toLowerCase().includes(pluginFilter.toLowerCase())
                    )
                    .map((b: any) => {
                      const inst = (pluginsData.installed || []).find((x: any) => x.bundle_id === b.bundle_id);
                      return (
                        <div key={b.bundle_id} className="p-2 rounded bg-slate-950 border border-slate-800 text-[9.5px] flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <div className="font-bold text-slate-100 truncate">{b.name}</div>
                            <div className="text-slate-400 truncate">{b.description}</div>
                          </div>
                          {!inst ? (
                            <button
                              type="button"
                              onClick={async () => {
                                await fridayApi.installPlugin(b.bundle_id);
                                await loadFastData();
                              }}
                              className="px-2 py-1 rounded bg-indigo-500/20 border border-indigo-400/40 text-indigo-300 font-bold whitespace-nowrap"
                            >
                              INSTALL
                            </button>
                          ) : (
                            <div className="flex items-center space-x-1">
                              <button
                                type="button"
                                onClick={async () => {
                                  await fridayApi.togglePlugin(b.bundle_id, !inst.enabled);
                                  await loadFastData();
                                }}
                                className={`px-2 py-1 rounded border font-bold whitespace-nowrap ${
                                  inst.enabled
                                    ? 'bg-emerald-500/20 border-emerald-400/40 text-emerald-300'
                                    : 'bg-slate-800 border-slate-700 text-slate-400'
                                }`}
                              >
                                {inst.enabled ? 'ENABLED' : 'DISABLED'}
                              </button>
                              <button
                                type="button"
                                onClick={async () => {
                                  await fridayApi.uninstallPlugin(b.bundle_id);
                                  await loadFastData();
                                }}
                                title="Uninstall plugin bundle"
                                className="px-1.5 py-1 rounded bg-red-900/30 border border-red-500/40 text-red-300"
                              >
                                <Trash2 className="w-3 h-3" />
                              </button>
                            </div>
                          )}
                        </div>
                      );
                    })}
                </div>
              </div>

              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!mcpName.trim() || !mcpCmd.trim()) return;
                  await fridayApi.addMcpServer(
                    mcpName.trim(),
                    mcpCmd.trim(),
                    mcpArgs.trim() ? mcpArgs.trim().split(/\s+/) : [],
                    true
                  );
                  setMcpName('');
                  setMcpCmd('');
                  setMcpArgs('');
                  await loadData();
                }}
                className="p-3 rounded-xl bg-slate-900/70 border border-teal-glow/20 space-y-2"
              >
                <div className="flex items-center justify-between text-[11px] font-bold text-teal-glow">
                  <span>MCP STDIO SERVERS ({mcpStatus.servers_connected || 0} connected)</span>
                  <button
                    type="button"
                    onClick={async () => { await fridayApi.discoverMcpTools(''); await loadData(); }}
                    className="px-2 py-0.5 rounded bg-teal-500/20 border border-teal-glow/40 text-[9px]"
                  >
                    DISCOVER ALL
                  </button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input value={mcpName} onChange={(e) => setMcpName(e.target.value)} placeholder="Server name" className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                  <input value={mcpCmd} onChange={(e) => setMcpCmd(e.target.value)} placeholder="Command (python/npx)" className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                </div>
                <input value={mcpArgs} onChange={(e) => setMcpArgs(e.target.value)} placeholder="Space-separated CLI args..." className="w-full bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                <button type="submit" className="w-full py-1 rounded bg-teal-500/20 border border-teal-glow/40 text-teal-glow font-bold text-[10px]">
                  REGISTER MCP SERVER
                </button>
                {(mcpStatus.servers || []).map((srv: any) => (
                  <div key={srv.name} className="p-2 rounded bg-slate-950 border border-slate-800 text-[10px] flex items-center justify-between">
                    <span className="font-bold text-cyan-300">{srv.name} ({srv.command})</span>
                    <span className={srv.connected ? 'text-emerald-400' : 'text-slate-400'}>
                      {srv.connected ? 'CONNECTED' : srv.enabled ? 'ENABLED' : 'DISABLED'}
                    </span>
                  </div>
                ))}
              </form>

              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!hookCommand.trim()) return;
                  await fridayApi.registerHook(hookEvent, hookName.trim() || 'hook', hookCommand.trim(), hookMatcher.trim() || '*');
                  setHookName('');
                  setHookCommand('');
                  await loadData();
                }}
                className="p-3 rounded-xl bg-slate-900/70 border border-cyan-500/20 space-y-2"
              >
                <div className="text-[11px] font-bold text-cyan-300">LIFECYCLE HOOKS (.friday/hooks.json)</div>
                <div className="grid grid-cols-3 gap-1.5">
                  <select value={hookEvent} onChange={(e) => setHookEvent(e.target.value)} className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]">
                    <option value="pre_tool">pre_tool</option>
                    <option value="post_tool">post_tool</option>
                    <option value="on_error">on_error</option>
                    <option value="on_workflow">on_workflow</option>
                  </select>
                  <input value={hookName} onChange={(e) => setHookName(e.target.value)} placeholder="Hook name" className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                  <input value={hookMatcher} onChange={(e) => setHookMatcher(e.target.value)} placeholder="Matcher (*)" className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                </div>
                <input value={hookCommand} onChange={(e) => setHookCommand(e.target.value)} placeholder="Shell hook command..." className="w-full bg-slate-950 border border-slate-800 rounded px-2 py-1 text-[10px]" />
                <button type="submit" className="w-full py-1 rounded bg-cyan-500/20 border border-cyan-400/40 text-cyan-300 font-bold text-[10px]">
                  ADD HOOK
                </button>
                {hooksList.map((h) => (
                  <div key={h.hook_id} className="p-2 rounded bg-slate-950 border border-slate-800 text-[9px] flex items-center justify-between">
                    <span className="truncate">{h.event} [{h.matcher}] {h.name}</span>
                    <button type="button" onClick={async () => { await fridayApi.deleteHook(h.hook_id); await loadData(); }} className="text-red-300">
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                ))}
              </form>
            </div>

            <div className="col-span-12 lg:col-span-7 flex flex-col space-y-3 min-h-0 overflow-y-auto pr-1">
              {/* MCP Server Full Capabilities & System Resilience SLA */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="p-3 rounded-xl bg-slate-900/70 border border-cyan-500/25 space-y-1.5 text-[10px]">
                  <div className="font-bold text-cyan-300 flex items-center justify-between">
                    <span>FRIDAY MCP SPEC (2024-11-05)</span>
                    <span className="text-emerald-300">{mcpInspect.tools_count || 0} tools</span>
                  </div>
                  <div className="text-slate-300">
                    Resources: <strong>{(mcpInspect.resources || []).length}</strong> • Prompts: <strong>{(mcpInspect.prompts || []).length}</strong>
                  </div>
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {(mcpInspect.prompts || []).slice(0, 6).map((pr: any) => (
                      <span key={pr.name} className="px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-[9px] text-teal-300">
                        /{pr.name}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-900/70 border border-emerald-500/25 space-y-1.5 text-[10px]">
                  <div className="font-bold text-emerald-300 flex items-center justify-between">
                    <span>RESILIENCE & WATCHDOG SLA</span>
                    <button
                      type="button"
                      onClick={async () => { await fridayApi.runSelfHealCheck(); await loadFastData(); }}
                      className="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-400/40 text-[9px]"
                    >
                      SELF-HEAL CHECK
                    </button>
                  </div>
                  {resilienceInfo && (
                    <div className="text-slate-300 space-y-0.5 text-[9.5px]">
                      <div>Watchdog PID: <strong className="text-teal-300">{resilienceInfo.watchdog_pid || 'standalone'}</strong> • WAL DB: <strong className="text-emerald-300">{resilienceInfo.sqlite_integrity}</strong></div>
                      <div>Disk Free: <strong>{resilienceInfo.disk_free_gb} GB</strong> • DevServers: <strong>{resilienceInfo.active_devservers}</strong> • Goals: <strong>{resilienceInfo.active_goals}</strong></div>
                    </div>
                  )}
                </div>
              </div>

              <div className="p-3 rounded-xl bg-slate-950/80 border border-teal-glow/20 space-y-2">
                <div className="text-[11px] font-bold text-teal-glow">PROGRAMMABLE PYTHON WORKFLOW DSL</div>
                <input value={wfDesc} onChange={(e) => setWfDesc(e.target.value)} className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1 text-[11px]" />
                <textarea value={wfScript} onChange={(e) => setWfScript(e.target.value)} rows={6} spellCheck={false} className="w-full bg-slate-900 border border-slate-800 rounded p-2.5 text-[11px] font-mono text-emerald-300" />
                <button
                  onClick={async () => {
                    const res = await fridayApi.runWorkflowScript(wfScript, wfDesc);
                    setWfOutput(JSON.stringify(res, null, 2));
                    await loadData();
                  }}
                  className="px-4 py-1.5 rounded bg-teal-500/20 border border-teal-glow/40 text-teal-glow font-bold text-[10px]"
                >
                  EXECUTE WORKFLOW SCRIPT
                </button>
                {wfOutput && <CodeBlock code={wfOutput} language="json" title="Workflow DSL Execution Result" />}
              </div>
              <div className="space-y-1.5">
                {wfRuns.slice(0, 6).map((r) => (
                  <div key={r.workflow_id} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800 text-[10px] flex items-center justify-between">
                    <span className="font-bold text-cyan-300">{r.description} ({r.workflow_id})</span>
                    <span className="text-emerald-300">{r.status} • {r.duration_sec}s</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {subTab === 'rules' && (
          <div className="h-full grid grid-cols-12 gap-4 min-h-0">
            <div className="col-span-12 lg:col-span-5 overflow-y-auto pr-1 space-y-3">
              <form onSubmit={handleSaveRule} className="p-3 rounded-xl bg-slate-900/70 border border-teal-glow/20 space-y-2">
                <div className="text-[11px] font-bold text-teal-glow flex items-center space-x-1.5">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>PERSISTENT PROJECT RULES (.friday/rules)</span>
                </div>
                <input
                  value={ruleName}
                  onChange={(e) => setRuleName(e.target.value)}
                  placeholder="Rule Name (e.g. ui_polish)"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <textarea
                  value={ruleBody}
                  onChange={(e) => setRuleBody(e.target.value)}
                  rows={2}
                  placeholder="Rule enforced across every app, game & subagent..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <button
                  type="submit"
                  className="w-full py-1.5 rounded-lg bg-teal-500/20 hover:bg-teal-500/30 border border-teal-glow/40 text-teal-glow font-bold text-[11px]"
                >
                  SAVE PROJECT RULE
                </button>
              </form>

              <form onSubmit={handleScheduleAutomation} className="p-3 rounded-xl bg-slate-900/70 border border-cyan-500/20 space-y-2">
                <div className="text-[11px] font-bold text-cyan-300 flex items-center space-x-1.5">
                  <Clock className="w-3.5 h-3.5" />
                  <span>SCHEDULED AUTONOMOUS CRON TASKS</span>
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    value={autoName}
                    onChange={(e) => setAutoName(e.target.value)}
                    placeholder="Job Name"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  />
                  <input
                    value={autoInterval}
                    onChange={(e) => setAutoInterval(e.target.value)}
                    placeholder="Interval (sec)"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  />
                  <input
                    value={autoCronExpr}
                    onChange={(e) => setAutoCronExpr(e.target.value)}
                    placeholder="Cron (*/5 * * * *)"
                    className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-[11px]"
                  />
                </div>
                <textarea
                  value={autoDirective}
                  onChange={(e) => setAutoDirective(e.target.value)}
                  rows={2}
                  placeholder="Autonomous task to execute on schedule..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                />
                <button
                  type="submit"
                  className="w-full py-1.5 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/40 text-cyan-300 font-bold text-[11px]"
                >
                  START RECURRING AUTOMATION
                </button>
              </form>

              <div className="space-y-1.5">
                {rules.map((r) => (
                  <div key={r.filename} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800 text-[10px]">
                    <div className="font-bold text-teal-300">{r.filename}</div>
                    <div className="text-slate-300 line-clamp-2 mt-0.5">{r.preview}</div>
                  </div>
                ))}
                {automations.map((a) => (
                  <div key={a.auto_id} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800 text-[10px] space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-cyan-300">{a.name} ({a.auto_id})</span>
                      <span className="text-[9px] text-emerald-300">{a.status} • {a.runs_completed} runs • {a.cron_expr || `every ${a.interval_seconds}s`}</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <button
                        type="button"
                        onClick={async () => { await fridayApi.triggerAutomationNow(a.auto_id); await loadData(); }}
                        className="text-[9px] px-2 py-0.5 rounded bg-cyan-500/20 border border-cyan-400/40 text-cyan-300 font-bold"
                      >
                        Run Now
                      </button>
                      {a.status === 'running' && (
                        <button
                          onClick={async () => { await fridayApi.stopAutomation(a.auto_id); await loadData(); }}
                          className="text-[9px] px-2 py-0.5 rounded bg-red-900/40 border border-red-500/30 text-red-300"
                        >
                          Stop Cron
                        </button>
                      )}
                    </div>
                  </div>
                ))}
                {ruleSources.length > 0 && (
                  <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-[9.5px] space-y-1">
                    <div className="font-bold text-teal-300">CROSS-COMPAT DISCOVERY (.friday / .agents / AGENTS.md)</div>
                    {ruleSources.map((src, i) => (
                      <div key={i} className="flex items-center justify-between text-slate-400">
                        <span>{src.path}</span>
                        <span className={src.exists ? 'text-emerald-300' : 'text-slate-600'}>
                          {src.exists ? `ACTIVE${src.count != null ? ` (${src.count})` : ''}` : 'absent'}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="col-span-12 lg:col-span-7 overflow-y-auto rounded-xl bg-slate-950/75 border border-teal-glow/15 p-3 space-y-2 select-text">
              <div className="text-[11px] font-bold text-teal-glow border-b border-teal-glow/15 pb-1.5 flex items-center justify-between">
                <span className="flex items-center space-x-1.5">
                  <Activity className="w-3.5 h-3.5" />
                  <span>LIVE EXECUTION TELEMETRY STREAM</span>
                </span>
                <span className="text-[9px] text-slate-400">{skills.length} custom skills loaded</span>
              </div>
              {liveEvents.length === 0 && (
                <div className="text-[11px] text-slate-500 py-4">No execution telemetry events recorded in this session yet.</div>
              )}
              {liveEvents.map((ev) => (
                <div key={ev.id} className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 text-[10px] flex items-start justify-between gap-2">
                  <div>
                    <span className="font-bold text-teal-300">#{ev.id} {ev.event}</span>
                    <div className="text-slate-300 font-mono text-[9px] mt-0.5">{JSON.stringify(ev.data || {})}</div>
                  </div>
                  <span className="text-[8px] text-slate-500 whitespace-nowrap">
                    {new Date((ev.timestamp || Date.now() / 1000) * 1000).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {subTab === 'diff' && (
          <div className="h-full overflow-y-auto space-y-3 pr-1 select-text">
            <div className="p-3 rounded-xl bg-slate-900/70 border border-teal-glow/20 flex flex-wrap items-center justify-between gap-2 select-none">
              <div className="flex items-center space-x-2 text-[10px]">
                <BookmarkCheck className="w-4 h-4 text-teal-glow" />
                <span className="font-bold text-teal-glow">WORKSPACE GIT CHECKPOINTS ({(diffData.checkpoints || []).length})</span>
                {checkpointStatus && <span className="text-emerald-300">{checkpointStatus}</span>}
              </div>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  const lbl = checkpointLabel.trim() || 'manual_snapshot';
                  const res = await fridayApi.createWorkspaceCheckpoint(lbl);
                  setCheckpointStatus(res?.message || 'Checkpoint saved');
                  setCheckpointLabel('');
                  await loadData();
                }}
                className="flex items-center space-x-2"
              >
                <input
                  value={checkpointLabel}
                  onChange={(e) => setCheckpointLabel(e.target.value)}
                  placeholder="Checkpoint label..."
                  className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-[10px]"
                />
                <button
                  type="submit"
                  className="px-3 py-1 rounded-lg bg-teal-500/20 hover:bg-teal-500/30 border border-teal-glow/40 text-teal-glow font-bold text-[10px]"
                >
                  SAVE CHECKPOINT
                </button>
              </form>
            </div>
            {(diffData.checkpoints || []).length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {(diffData.checkpoints || []).slice(0, 8).map((cp: any) => (
                  <div key={cp.filename} className="flex items-center space-x-1.5 px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-[9px] text-slate-300">
                    <span>{cp.filename} ({cp.size_kb} KB)</span>
                    <button
                      onClick={async () => {
                        const res = await fridayApi.restoreWorkspaceCheckpoint(cp.filename, false);
                        setCheckpointStatus(res?.message || 'Restored');
                        await loadData();
                      }}
                      title="Safely restore this checkpoint"
                      className="text-cyan-300 hover:text-teal-glow flex items-center space-x-0.5 font-bold"
                    >
                      <RotateCcw className="w-2.5 h-2.5" />
                      <span>RESTORE</span>
                    </button>
                  </div>
                ))}
              </div>
            )}
            <div className="grid grid-cols-12 gap-3">
              <div className="col-span-12 lg:col-span-4 space-y-1.5">
                <div className="text-[10px] font-bold text-cyan-300 uppercase">
                  CHANGED FILES ({(diffFilesData.files || []).length})
                </div>
                {(diffFilesData.files || []).length === 0 && (
                  <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 text-[10px] text-slate-400">
                    Working tree clean.
                  </div>
                )}
                {(diffFilesData.files || []).map((f) => (
                  <div
                    key={f.path}
                    onClick={() => setSelectedDiffFile(f.path)}
                    className={`p-2 rounded-lg border text-[10px] flex items-center justify-between gap-2 cursor-pointer ${
                      selectedDiffFile === f.path
                        ? 'bg-teal-950/60 border-teal-glow/50 text-teal-glow'
                        : 'bg-slate-900/60 border-slate-800 text-slate-300'
                    }`}
                  >
                    <div className="flex items-center space-x-1.5 min-w-0">
                      <span className="px-1 py-0.5 rounded bg-slate-950 border border-slate-700 font-bold text-[9px] text-amber-300">
                        {f.status}
                      </span>
                      <span className="truncate">{f.path}</span>
                    </div>
                    <button
                      type="button"
                      onClick={async (e) => {
                        e.stopPropagation();
                        const r = await fridayApi.revertWorkspaceFile(f.path);
                        setCheckpointStatus(`Reverted ${r.path} (safety backup: ${r.checkpoint || 'ok'})`);
                        await loadData();
                      }}
                      title="Safely checkpoint & revert file"
                      className="px-1.5 py-0.5 rounded bg-red-900/30 border border-red-500/40 text-red-300 text-[9px] font-bold whitespace-nowrap"
                    >
                      REVERT
                    </button>
                  </div>
                ))}
              </div>
              <div className="col-span-12 lg:col-span-8">
                {selectedDiffFile && diffFilesData.diffs?.[selectedDiffFile] ? (
                  <div className="rounded-xl bg-slate-950/90 border border-teal-glow/20 overflow-hidden">
                    <div className="px-3 py-1.5 bg-slate-900/90 border-b border-teal-glow/15 flex items-center justify-between text-[10px] font-bold text-teal-300">
                      <span>FILE DIFF: {selectedDiffFile}</span>
                      <button
                        type="button"
                        onClick={() => setDiffSplitMode((v) => !v)}
                        className="px-2 py-0.5 rounded bg-cyan-500/20 border border-cyan-400/40 text-cyan-200 text-[9px]"
                      >
                        {diffSplitMode ? 'UNIFIED VIEW' : 'SPLIT SIDE-BY-SIDE'}
                      </button>
                    </div>
                    {diffSplitMode ? (
                      <div className="grid grid-cols-2 divide-x divide-slate-800 overflow-x-auto max-h-72 text-[10px] font-mono leading-relaxed">
                        <div className="p-2 bg-red-950/10">
                          {diffFilesData.diffs[selectedDiffFile]
                            .split('\n')
                            .filter((ln) => !ln.startsWith('+') || ln.startsWith('+++'))
                            .map((line, i) => (
                              <div key={i} className={`px-1 whitespace-pre ${line.startsWith('-') ? 'text-red-300 bg-red-950/35' : 'text-slate-400'}`}>
                                {line}
                              </div>
                            ))}
                        </div>
                        <div className="p-2 bg-emerald-950/10">
                          {diffFilesData.diffs[selectedDiffFile]
                            .split('\n')
                            .filter((ln) => !ln.startsWith('-') || ln.startsWith('---'))
                            .map((line, i) => (
                              <div key={i} className={`px-1 whitespace-pre ${line.startsWith('+') ? 'text-emerald-300 bg-emerald-950/35' : 'text-slate-400'}`}>
                                {line}
                              </div>
                            ))}
                        </div>
                      </div>
                    ) : (
                      <div className="p-2.5 overflow-x-auto max-h-72 text-[10.5px] font-mono leading-relaxed">
                        {diffFilesData.diffs[selectedDiffFile].split('\n').map((line, i) => {
                          const cls = line.startsWith('+') && !line.startsWith('+++')
                            ? 'text-emerald-300 bg-emerald-950/30'
                            : line.startsWith('-') && !line.startsWith('---')
                            ? 'text-red-300 bg-red-950/30'
                            : line.startsWith('@@')
                            ? 'text-cyan-300 bg-cyan-950/25'
                            : 'text-slate-300';
                          return (
                            <div key={i} className={`px-1.5 whitespace-pre ${cls}`}>
                              {line}
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                ) : (
                  <CodeBlock code={diffData.status || 'Clean workspace'} language="text" title="Git Workspace Status" />
                )}
              </div>
            </div>
            <CodeBlock code={diffData.diff || 'No tracked modifications'} language="diff" title="Unified Git Diff" />
          </div>
        )}

        {subTab === 'tools' && (
          <div className="h-full flex flex-col space-y-3 min-h-0">
            <div className="flex items-center space-x-2 bg-slate-900/70 border border-teal-glow/20 rounded-xl px-3 py-2">
              <Search className="w-3.5 h-3.5 text-teal-glow" />
              <input
                type="text"
                value={toolFilter}
                onChange={(e) => setToolFilter(e.target.value)}
                placeholder="Filter FRIDAY's live tools (e.g., grep, git, browser, swarm, game, app, verify)..."
                className="flex-1 bg-transparent text-[11px] text-slate-100 placeholder-slate-500 focus:outline-none"
              />
            </div>
            <div className="flex-1 overflow-y-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5 pr-1">
              {filteredTools.map((t) => (
                <div
                  key={t.name}
                  className="p-3 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-teal-glow/30 space-y-1 select-text"
                >
                  <div className="text-[11px] font-bold text-teal-glow truncate">{t.name}</div>
                  <div className="text-[10px] text-slate-300 font-sans leading-snug">{t.description || 'Active tool'}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
