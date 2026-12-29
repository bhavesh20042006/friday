import React, { useEffect } from 'react';
import { useFridayStore } from './store/useFridayStore';
import { TopBar } from './components/Layout/TopBar';
import { SideNav } from './components/Layout/SideNav';
import { MasterCockpit } from './routes/MasterCockpit';
import { Dashboard } from './routes/Dashboard';
import { Settings } from './routes/Settings';
import { CoTPipelineTile } from './components/Tiles/CoTPipelineTile';
import { WorldModelTile } from './components/Tiles/WorldModelTile';
import { MemoryTile } from './components/Tiles/MemoryTile';
import { ResourceTile } from './components/Tiles/ResourceTile';
import { ArtifactsDiffTile } from './components/Tiles/ArtifactsDiffTile';
import { TileContainer } from './components/Layout/TileContainer';
import { ConstellationBackground } from './components/Hologram/ConstellationBackground';
import { GitFork, Share2, Database, Cpu } from 'lucide-react';

export const App: React.FC = () => {
  const { activeTab, initStore, pollTelemetry, theme } = useFridayStore();

  useEffect(() => {
    initStore();
    const pollInterval = setInterval(() => {
      pollTelemetry();
    }, 2000);
    return () => clearInterval(pollInterval);
  }, []);

  const renderActiveView = () => {
    switch (activeTab) {
      case 'omni-core':
        return <MasterCockpit />;
      case 'overview':
        return <Dashboard />;
      case 'cot':
        return (
          <div className="h-full">
            <TileContainer 
              id="cot-pipeline" 
              title="Chain-of-Thought Reasoning Pipeline DAG" 
              icon={<GitFork className="w-4 h-4 text-teal-glow" />}
              colSpan={4}
              className="h-full"
            >
              <CoTPipelineTile />
            </TileContainer>
          </div>
        );
      case 'world':
        return (
          <div className="h-full">
            <TileContainer 
              id="world-model" 
              title="Epistemic World-Model Knowledge Graph" 
              icon={<Share2 className="w-4 h-4 text-teal-300" />}
              colSpan={4}
              className="h-full"
            >
              <WorldModelTile />
            </TileContainer>
          </div>
        );
      case 'memory':
        return (
          <div className="h-full">
            <TileContainer 
              id="memory-hierarchy" 
              title="Cognitive 5-Tier Memory Hierarchy" 
              icon={<Database className="w-4 h-4 text-blue-400" />}
              colSpan={4}
              className="h-full"
            >
              <MemoryTile />
            </TileContainer>
          </div>
        );
      case 'resources':
        return (
          <div className="h-full">
            <TileContainer 
              id="telemetry-resources" 
              title="NVIDIA RTX 4050 & Dual-Mesh Telemetry" 
              icon={<Cpu className="w-4 h-4 text-amber-400" />}
              colSpan={4}
              className="h-full"
            >
              <ResourceTile />
            </TileContainer>
          </div>
        );
      case 'artifacts':
        return <ArtifactsDiffTile />;
      case 'settings':
        return <Settings />;
      default:
        return <MasterCockpit />;
    }
  };

  return (
    <div className={`h-screen flex flex-col bg-hud-bg text-slate-100 relative overflow-hidden ${theme}`}>
      {/* Cinematic Deep Space & Constellation Background */}
      <ConstellationBackground />
      <div className="cockpit-bg" />
      <div className="hologram-grid fixed inset-0 pointer-events-none z-0 opacity-40" />
      <div className="scanline-overlay fixed inset-0 pointer-events-none z-[1] opacity-20" />
      <div className="noise-overlay z-[2]" />

      {/* Top Cockpit Header */}
      <TopBar />

      {/* Animated gradient beam line under header */}
      <div className="gradient-line relative z-20" />

      {/* Main Cockpit Body: SideNav | Full Integrated Cockpit */}
      <div className="flex-1 flex overflow-hidden z-10 relative">
        {/* Slim Tactical Side Navigation */}
        <SideNav />

        {/* Main View Area */}
        <main className="flex-1 overflow-hidden p-3 md:p-3.5 relative">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
};

export default App;
