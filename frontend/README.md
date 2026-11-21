# ◈ F.R.I.D.A.Y. — Autonomous AGI HUD & Cockpit Console

> **The Tony Stark-Level Autonomous Control Interface for Bhavesh Khullar**

Built with **React 18**, **TypeScript**, **TailwindCSS**, **Zustand**, **React-Flow / Cytoscape.js**, and **Recharts**.

---

## 🎨 1. Visual Language & Branding

| Attribute | Specification | Rationale |
|:---|:---|:---|
| **Primary Color** | **Teal (`#008080`)** / Cyan Glow (`#00F0FF`) | Core brand color; high-contrast readability against obsidian glass. |
| **Secondary Palette** | **Accent Amber (`#FFBF00`)**; **Slate Gray (`#2F4F4F`)**; Crisp White | Strict visual hierarchy for warnings, container panels, and data traces. |
| **Theme** | **Dark Mode Default** (with instant light cockpit toggle) | Minimizes fatigue during long telemetry operations; mirrors cockpit aesthetic. |
| **Typography** | `Inter` (UI elements) + `Roboto Mono` (code/trace windows) | Ultra-clean scanning of live AST snippets and CoT reasoning DAG steps. |
| **Iconography** | `Lucide-React` (styled with thin-stroke geometry) | Sharp, futuristic Stark HUD aesthetic. |
| **Layout Metaphor** | **Modular Dashboard with Draggable / Resizable Tiles** | Grafana-style customizability: resize 1x-4x, toggle, minimize, maximize. |

---

## 🧱 2. Subsystem Tile Architecture

- **Chain-of-Thought (CoT) Reasoning Flow (`CoTPipelineTile.tsx`)**
  Step-by-step reasoning DAG (Observation ⟶ Hypothesis ⟶ Symbolic Logic ⟶ Verification ⟶ Decision) with interactive step inspection and AST code preview.
- **World-Model Knowledge Graph (`WorldModelTile.tsx`)**
  Interactive Cytoscape.js physics graph displaying entities (Bhavesh Khullar, F.R.I.D.A.Y. Core, RTX 4050, SmolAgents sandbox), relations, and real-time synchronization.
- **Unified Memory Hierarchy (`MemoryTile.tsx`)**
  5-tier hierarchical memory viewer (L1 Working, L2 Short-Term, L3 Episodic, L4 Semantic, L5 Archival) with live tag filtering and relevance scoring.
- **Telemetry & Compute Matrix (`ResourceTile.tsx`)**
  High-frequency Recharts area graphs displaying real-time NVIDIA GeForce RTX 4050 GPU utilization, VRAM (6GB GDDR6), CPU 16-thread load, and DDR5 RAM.
- **AGI Steering & Autonomous Horizon (`AgiCoreTile.tsx`)**
  Autonomous meta-loop controller, hierarchical goal progress (Immediate, Tactical, Strategic), and live cognitive thought stream.
- **Neural Command Console (`ChatConsoleTile.tsx`)**
  Real-time conversational interface with SpeechBrain biometric authentication, Cartesia Sonic TTS vocalization, Faster-Whisper acoustic input, and Human-in-the-Loop safety approval gates.
- **Edge-Cloud Hybrid Mesh (`EdgeCloudTile.tsx`)**
  Zero-copy dual-mesh visual topology connecting Local RTX 4050 Edge Cortex with Cloud Muscle Cluster.
- **AST Self-Healing Watcher (`SelfHealingTile.tsx`)**
  Live audit log of intercepted runtime exceptions, automated AST patches, and regression verifications.

---

## ⚡ 3. Quick Start

### Development Mode (with Instant HMR):
```bash
cd frontend
npm install
npm run dev
```
Accessible at: `http://localhost:3000` (automatically proxies `/api` and `/ws` to FastAPI backend on port 5000).

### Production Build:
```bash
cd frontend
npm run build
```
Build output is saved to `frontend/dist`. The backend in `friday/server.py` automatically mounts and serves this production build when running:
```bash
python -m friday run
```
or
```bash
uvicorn friday.server:app --port 5000
```
Open `http://127.0.0.1:5000` to interact with the full HUD!
