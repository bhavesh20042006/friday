import React, { useEffect, useRef, useState } from 'react';
import cytoscape from 'cytoscape';
import { 
  ZoomIn, 
  ZoomOut, 
  RotateCcw, 
  Database,
  X,
  Layers,
  Sparkles
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { WorldNode } from '../../types';

export const WorldModelTile: React.FC = () => {
  const { worldGraph } = useFridayStore();
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const [selectedEntity, setSelectedEntity] = useState<WorldNode | null>(null);

  useEffect(() => {
    if (!containerRef.current || !worldGraph) return;

    const cyElements = [
      ...worldGraph.nodes.map((n) => ({
        data: {
          id: n.id,
          label: n.label,
          category: n.category,
          connections: n.connections,
        },
      })),
      ...worldGraph.edges.map((e) => ({
        data: {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.relation,
          weight: e.weight,
        },
      })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements: cyElements,
      style: [
        {
          selector: 'node',
          style: {
            'label': 'data(label)',
            'color': '#f8fafc',
            'font-family': 'Roboto Mono, monospace',
            'font-size': '10px',
            'font-weight': 'bold',
            'text-valign': 'bottom',
            'text-margin-y': 6,
            'text-background-color': '#060b14',
            'text-background-opacity': 0.9,
            'text-background-padding': '3px',
            'text-background-shape': 'roundrectangle',
            'background-color': '#0f766e',
            'border-width': 2,
            'border-color': '#00f0ff',
            'width': 34,
            'height': 34,
            'overlay-opacity': 0,
            'transition-property': 'background-color, border-color, width, height',
            'transition-duration': 0.2,
          },
        },
        {
          selector: 'node[category = "human"]',
          style: {
            'background-color': '#b45309',
            'border-color': '#fbbf24',
            'border-width': 2.5,
            'width': 44,
            'height': 44,
          },
        },
        {
          selector: 'node[category = "system"]',
          style: {
            'background-color': '#0d9488',
            'border-color': '#00f0ff',
            'border-width': 2,
            'width': 38,
            'height': 38,
          },
        },
        {
          selector: 'node[category = "device"]',
          style: {
            'background-color': '#1d4ed8',
            'border-color': '#60a5fa',
            'border-width': 2,
            'width': 32,
            'height': 32,
          },
        },
        {
          selector: 'node:selected',
          style: {
            'border-color': '#00f0ff',
            'border-width': 3.5,
            'background-color': '#00f0ff',
            'color': '#00f0ff',
          },
        },
        {
          selector: 'edge',
          style: {
            'width': 1.5,
            'line-color': 'rgba(0, 240, 255, 0.45)',
            'target-arrow-color': '#00f0ff',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'label': 'data(label)',
            'font-size': '8px',
            'font-family': 'Roboto Mono, monospace',
            'color': '#cbd5e1',
            'text-rotation': 'autorotate',
            'text-background-opacity': 0.9,
            'text-background-color': '#04080e',
            'text-background-padding': '2px',
          },
        },
      ],
      layout: {
        name: 'cose',
        animate: false,
        padding: 24,
        nodeRepulsion: () => 8000,
        idealEdgeLength: () => 95,
      },
      userZoomingEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: false,
    });

    cy.on('tap', 'node', (evt) => {
      const nodeData = evt.target.data();
      const entity = worldGraph.nodes.find((n) => n.id === nodeData.id);
      if (entity) setSelectedEntity(entity);
    });

    cyRef.current = cy;

    // Center and fit properly after container bounds calculate
    const timer = setTimeout(() => {
      try {
        cy.resize();
        cy.fit(undefined, 18);
        cy.center();
      } catch {}
    }, 120);

    const resizeObserver = new ResizeObserver(() => {
      try {
        cy.resize();
        cy.fit(undefined, 18);
        cy.center();
      } catch {}
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      clearTimeout(timer);
      resizeObserver.disconnect();
      cy.destroy();
    };
  }, [worldGraph]);

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.25);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.8);
  const handleReset = () => cyRef.current?.fit();

  return (
    <div className="h-full flex flex-col space-y-2.5 relative font-mono">
      {/* Top Controls Bar */}
      <div className="flex items-center justify-between z-10 select-none">
        <div className="flex items-center space-x-2 text-[10px] text-slate-400">
          <Database className="w-3.5 h-3.5 text-teal-glow" />
          <span>Nodes: <strong className="text-teal-300">{worldGraph?.entitiesCount || 12}</strong></span>
          <span>•</span>
          <span>Edges: <strong className="text-teal-300">{worldGraph?.relationsCount || 12}</strong></span>
        </div>

        <div className="flex items-center space-x-1 glass-panel-dark rounded-lg p-0.5 border border-teal-glow/10">
          <button 
            onClick={handleZoomIn} 
            className="p-1 hover:bg-slate-800/60 text-slate-400 hover:text-teal-glow rounded-md transition-colors" 
            title="Zoom In"
          >
            <ZoomIn className="w-3.5 h-3.5" />
          </button>
          <button 
            onClick={handleZoomOut} 
            className="p-1 hover:bg-slate-800/60 text-slate-400 hover:text-teal-glow rounded-md transition-colors" 
            title="Zoom Out"
          >
            <ZoomOut className="w-3.5 h-3.5" />
          </button>
          <button 
            onClick={handleReset} 
            className="p-1 hover:bg-slate-800/60 text-slate-400 hover:text-teal-glow rounded-md transition-colors" 
            title="Reset View"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Graph Visualizer Canvas */}
      <div className="flex-1 glass-panel-dark rounded-xl relative overflow-hidden min-h-[280px]">
        <div ref={containerRef} className="w-full h-full absolute inset-0 cursor-grab active:cursor-grabbing" />

        {/* Legend */}
        <div className="absolute bottom-2.5 left-2.5 flex items-center space-x-3 px-2.5 py-1.5 rounded-lg glass-panel text-[9px] select-none z-10 border border-teal-glow/10">
          <div className="flex items-center space-x-1.5">
            <span className="w-2 h-2 rounded-full bg-amber-400 shadow-[0_0_6px_rgba(251,191,36,0.5)]" />
            <span className="text-slate-300">Operator</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="w-2 h-2 rounded-full bg-teal-400 shadow-[0_0_6px_rgba(0,240,255,0.5)]" />
            <span className="text-slate-300">System</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="w-2 h-2 rounded-full bg-blue-400 shadow-[0_0_6px_rgba(96,165,250,0.5)]" />
            <span className="text-slate-300">Device</span>
          </div>
        </div>

        {/* Entity Inspector Flyout */}
        {selectedEntity && (
          <div className="absolute top-2.5 right-2.5 max-w-[240px] glass-panel rounded-xl p-3 text-[11px] z-10 border border-teal-glow/20 space-y-1.5 animate-fade-in-up">
            <div className="flex items-center justify-between border-b border-teal-glow/10 pb-1.5">
              <span className="text-teal-glow font-bold truncate">{selectedEntity.label}</span>
              <button onClick={() => setSelectedEntity(null)} className="text-slate-500 hover:text-white p-0.5">
                <X className="w-3 h-3" />
              </button>
            </div>
            <div className="text-[10px] text-slate-400">Class: <span className="text-slate-200 capitalize font-medium">{selectedEntity.category}</span></div>
            <div className="text-[10px] text-slate-400">Node ID: <span className="text-teal-300">{selectedEntity.id}</span></div>
            <div className="text-[10px] text-slate-400">Links: <span className="text-emerald-400 font-bold">{selectedEntity.connections} active</span></div>
            <div className="text-[9px] text-slate-500 pt-1 border-t border-slate-800/60">Updated: {selectedEntity.lastUpdated}</div>
          </div>
        )}
      </div>
    </div>
  );
};
