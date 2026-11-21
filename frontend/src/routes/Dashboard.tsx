import React from 'react';
import { 
  GitFork, 
  Share2, 
  Database, 
  Cpu, 
  Target, 
  Network,
  ShieldCheck,
  Terminal
} from 'lucide-react';
import { useFridayStore } from '../store/useFridayStore';
import { TileContainer } from '../components/Layout/TileContainer';
import { CoTPipelineTile } from '../components/Tiles/CoTPipelineTile';
import { WorldModelTile } from '../components/Tiles/WorldModelTile';
import { ResourceTile } from '../components/Tiles/ResourceTile';
import { MemoryTile } from '../components/Tiles/MemoryTile';
import { AgiCoreTile } from '../components/Tiles/AgiCoreTile';
import { EdgeCloudTile } from '../components/Tiles/EdgeCloudTile';
import { SelfHealingTile } from '../components/Tiles/SelfHealingTile';
import { ChatConsoleTile } from '../components/Tiles/ChatConsoleTile';
import { TileId } from '../types';

export const Dashboard: React.FC = () => {
  const { tiles } = useFridayStore();

  const renderTileContent = (id: TileId) => {
    switch (id) {
      case 'cot-pipeline': return <CoTPipelineTile />;
      case 'world-model': return <WorldModelTile />;
      case 'chat-console': return <ChatConsoleTile />;
      case 'agi-steering': return <AgiCoreTile />;
      case 'telemetry-resources': return <ResourceTile />;
      case 'edge-cloud': return <EdgeCloudTile />;
      case 'memory-hierarchy': return <MemoryTile />;
      case 'self-healing': return <SelfHealingTile />;
      default: return null;
    }
  };

  const getTileIcon = (id: TileId) => {
    switch (id) {
      case 'cot-pipeline': return <GitFork className="w-4 h-4 text-teal-glow" />;
      case 'world-model': return <Share2 className="w-4 h-4 text-teal-300" />;
      case 'chat-console': return <Terminal className="w-4 h-4 text-teal-glow" />;
      case 'agi-steering': return <Target className="w-4 h-4 text-teal-glow" />;
      case 'telemetry-resources': return <Cpu className="w-4 h-4 text-amber-400" />;
      case 'edge-cloud': return <Network className="w-4 h-4 text-blue-400" />;
      case 'memory-hierarchy': return <Database className="w-4 h-4 text-blue-400" />;
      case 'self-healing': return <ShieldCheck className="w-4 h-4 text-emerald-400" />;
      default: return null;
    }
  };

  const getCustomColSpan = (id: TileId, originalSpan: number): number => {
    switch (id) {
      case 'cot-pipeline': return 2; // 6 cols (half width)
      case 'world-model': return 2;  // 6 cols (half width)
      case 'chat-console': return 2; // 6 cols (half width)
      case 'agi-steering': return 2; // 6 cols (half width)
      case 'telemetry-resources': return 1; // 3 cols (quarter width)
      case 'edge-cloud': return 1;          // 3 cols (quarter width)
      case 'memory-hierarchy': return 1;    // 3 cols (quarter width)
      case 'self-healing': return 1;        // 3 cols (quarter width)
      default: return originalSpan;
    }
  };

  const visibleTiles = tiles.filter((t) => t.visible);

  return (
    <div className="h-full overflow-y-auto pr-1">
      <div className="grid grid-cols-12 gap-4 pb-8 auto-rows-min">
        {visibleTiles.map((tile) => (
          <TileContainer
            key={tile.id}
            id={tile.id}
            title={tile.title}
            icon={getTileIcon(tile.id)}
            colSpan={getCustomColSpan(tile.id, tile.colSpan)}
          >
            {renderTileContent(tile.id)}
          </TileContainer>
        ))}
      </div>
    </div>
  );
};
