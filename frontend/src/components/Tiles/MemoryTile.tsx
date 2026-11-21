import React, { useState } from 'react';
import { 
  Database, 
  Search, 
  Tag, 
  ChevronRight, 
  ChevronDown,
  Layers,
  Sparkles
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { MemoryLayerItem } from '../../types';

export const MemoryTile: React.FC = () => {
  const { memoryLayers } = useFridayStore();
  const [selectedLayer, setSelectedLayer] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [expandedItem, setExpandedItem] = useState<string | null>(null);

  const filteredMemories = memoryLayers.filter((m) => {
    const matchesLayer = selectedLayer === 'all' || m.layer === selectedLayer;
    const matchesQuery = !searchQuery || 
      m.key.toLowerCase().includes(searchQuery.toLowerCase()) || 
      m.value.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.tags.some(t => t.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchesLayer && matchesQuery;
  });

  const layersList = [
    { id: 'all', label: 'All Tiers' },
    { id: 'L1-Working', label: 'L1 Working' },
    { id: 'L2-ShortTerm', label: 'L2 Short-Term' },
    { id: 'L3-Episodic', label: 'L3 Episodic' },
    { id: 'L4-Semantic', label: 'L4 Semantic' },
    { id: 'L5-Archival', label: 'L5 Archival' },
  ];

  const getLayerColor = (layer: string) => {
    switch (layer) {
      case 'L1-Working': return 'text-amber-400 bg-amber-500/10 border-amber-500/20';
      case 'L2-ShortTerm': return 'text-teal-400 bg-teal-500/10 border-teal-500/20';
      case 'L3-Episodic': return 'text-blue-400 bg-blue-500/10 border-blue-500/20';
      case 'L4-Semantic': return 'text-purple-400 bg-purple-500/10 border-purple-500/20';
      case 'L5-Archival': return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20';
      default: return 'text-slate-400 bg-slate-800/60 border-slate-700/50';
    }
  };

  return (
    <div className="h-full flex flex-col space-y-3 font-mono">
      {/* Search & Filter */}
      <div className="flex flex-col sm:flex-row items-center gap-2">
        <div className="relative flex-1 w-full">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search memory graph, entities, tags..."
            className="w-full bg-slate-900/40 border border-teal-glow/10 rounded-xl pl-8 pr-3 py-1.5 text-[11px] text-slate-200 placeholder-slate-600 focus:outline-none focus:border-teal-glow/30 transition-all duration-300"
          />
        </div>

        {/* Tier filter pills */}
        <div className="flex items-center space-x-1 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0">
          {layersList.map((layer) => (
            <button
              key={layer.id}
              onClick={() => setSelectedLayer(layer.id)}
              className={`px-2 py-1 rounded-lg text-[9px] whitespace-nowrap transition-all duration-200 ${
                selectedLayer === layer.id
                  ? 'bg-teal-500/15 text-teal-glow border border-teal-glow/30 font-bold shadow-hud-glow'
                  : 'bg-slate-900/40 text-slate-500 hover:text-slate-300 border border-slate-800/60'
              }`}
            >
              {layer.label}
            </button>
          ))}
        </div>
      </div>

      {/* Hierarchical Memory List */}
      <div className="flex-1 overflow-y-auto space-y-2 pr-1 min-h-0">
        {filteredMemories.map((item) => {
          const isExpanded = expandedItem === item.id;
          return (
            <div
              key={item.id}
              className={`p-2.5 rounded-xl border transition-all duration-300 ${
                isExpanded
                  ? 'glass-panel border-teal-glow/30 shadow-hud-glow'
                  : 'bg-slate-900/40 border-slate-800/70 hover:border-teal-glow/15'
              }`}
            >
              <div 
                className="flex items-center justify-between cursor-pointer select-none"
                onClick={() => setExpandedItem(isExpanded ? null : item.id)}
              >
                <div className="flex items-center space-x-2 min-w-0">
                  {isExpanded ? (
                    <ChevronDown className="w-3.5 h-3.5 text-teal-glow flex-shrink-0" />
                  ) : (
                    <ChevronRight className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                  )}
                  <span className="text-[11px] font-bold text-slate-200 truncate">{item.key}</span>
                  <span className={`text-[8px] px-1.5 py-0.5 rounded-md border flex-shrink-0 ${getLayerColor(item.layer)}`}>
                    {item.layer}
                  </span>
                </div>
                <div className="flex items-center space-x-2 text-[9px] text-slate-400 flex-shrink-0 ml-2">
                  <span>Relevance:</span>
                  <span className="text-emerald-400 font-bold">{item.relevance}%</span>
                </div>
              </div>

              {isExpanded && (
                <div className="mt-2.5 pt-2 border-t border-teal-glow/10 text-[11px] space-y-2 text-slate-300 animate-fade-in-up">
                  <p className="bg-slate-950/70 p-2.5 rounded-lg border border-teal-glow/10 text-teal-200/90 leading-relaxed text-[11px]">
                    {item.value}
                  </p>
                  <div className="flex items-center space-x-2 pt-0.5">
                    <Tag className="w-3 h-3 text-slate-500" />
                    <div className="flex flex-wrap gap-1">
                      {item.tags.map((tag) => (
                        <span key={tag} className="text-[8px] px-1.5 py-0.5 rounded-md bg-teal-950/60 text-teal-400/80 border border-teal-800/40">
                          #{tag}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
