export type TileId = 
  | 'cot-pipeline'
  | 'world-model'
  | 'memory-hierarchy'
  | 'telemetry-resources'
  | 'agi-steering'
  | 'chat-console'
  | 'self-healing'
  | 'edge-cloud'
  | 'omni-hive'
  | 'digital-life';

export interface TileLayout {
  id: TileId;
  title: string;
  category: 'core' | 'reasoning' | 'infrastructure' | 'intelligence';
  visible: boolean;
  order: number;
  colSpan: number; // 1 to 4
  rowSpan?: number;
}

export interface SystemStatus {
  online: boolean;
  version: string;
  codename: string;
  llm: {
    provider: string;
    model: string;
    active: boolean;
  };
  multi_ai: {
    count: number;
    consensus: boolean;
  };
  tts: {
    engine: string;
    premium: boolean;
  };
  stt: {
    model: string;
    device: string;
  };
  safety_mode: 'strict' | 'moderate' | 'permissive';
  iot: {
    home_assistant: boolean;
    mqtt: boolean;
  };
  tools_count: number;
  imports_count: number;
}

export interface SystemMetrics {
  cpu: {
    percent: number;
    cores: number;
    freq: number;
  };
  memory: {
    total_gb: number;
    used_gb: number;
    percent: number;
  };
  disk: {
    total_gb: number;
    used_gb: number;
    percent: number;
  };
  platform: {
    system: string;
    release: string;
    machine: string;
    hostname: string;
  };
  uptime: number;
}

export interface CoTStep {
  id: string;
  stepNumber: number;
  title: string;
  type: 'observe' | 'hypothesize' | 'reason' | 'execute' | 'verify' | 'conclude';
  status: 'idle' | 'running' | 'completed' | 'alert';
  detail: string;
  codeSnippet?: string;
  confidence: number;
  durationMs: number;
}

export interface CoTExecution {
  id: string;
  problem: string;
  steps: CoTStep[];
  activeStepId: string | null;
  overallConfidence: number;
  status: 'idle' | 'reasoning' | 'completed' | 'diverged';
  hypothesisTested: number;
}

export interface WorldNode {
  id: string;
  label: string;
  category: 'human' | 'system' | 'device' | 'concept' | 'memory' | 'protocol';
  status?: 'active' | 'synced' | 'quarantined';
  connections: number;
  lastUpdated: string;
}

export interface WorldEdge {
  id: string;
  source: string;
  target: string;
  relation: string;
  weight: number;
}

export interface WorldModelGraph {
  nodes: WorldNode[];
  edges: WorldEdge[];
  lastHarvest: string;
  entitiesCount: number;
  relationsCount: number;
}

export interface MemoryLayerItem {
  id: string;
  key: string;
  value: string;
  layer: 'L1-Working' | 'L2-ShortTerm' | 'L3-Episodic' | 'L4-Semantic' | 'L5-Archival';
  relevance: number; // 0-100
  ttl?: string;
  tags: string[];
}

export interface HardwareStatus {
  gpu: {
    name: string;
    vramTotal: number;
    vramUsed: number;
    vramPercent: number;
    temperature: number;
    utilization: number;
    clockSpeedMhz: number;
  };
  edgeCloud: {
    localMode: 'Edge-Cortex (RTX 4050)' | 'Hybrid Dual-Mesh' | 'Cloud Muscle';
    localTps: number;
    cloudLatencyMs: number;
    activeProvider: string;
    failoverStatus: 'nominal' | 'degraded' | 'rerouting';
  };
}

export interface AgiGoal {
  id: string;
  title: string;
  description: string;
  horizon: 'Immediate' | 'Tactical' | 'Strategic';
  priority: number;
  progress: number;
  status: 'active' | 'paused' | 'evaluating' | 'completed';
}

export interface AgiThought {
  id: string;
  timestamp: string;
  thought: string;
  rationale?: string;
  action?: string;
}

export interface SelfHealingLog {
  id: string;
  timestamp: string;
  component: string;
  error: string;
  resolution: string;
  status: 'patched' | 'recompiling' | 'quarantined';
  patchDiff?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  intent?: string;
  confidence?: number;
  emotionalState?: string;
  code?: string;
  needsApproval?: boolean;
  approvalReasons?: string[];
  executionResult?: string;
}
