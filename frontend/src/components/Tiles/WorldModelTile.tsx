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
  const [renderedCount, setRenderedCount] = useState<number>(0);

  useEffect(() => {
    if (!containerRef.current || !worldGraph) return;

    // Normalize both flat WorldNode[] and Cytoscape { data } shapes, and cap visual density so layout never stalls
    const rawNodes: WorldNode[] = [];
    const seenIds = new Set<string>();
    for (const rawNode of worldGraph.nodes as any[]) {
      const nd = rawNode?.data ?? rawNode;
      const id = String(nd?.id ?? '').trim();
      if (!id || seenIds.has(id)) continue;
      seenIds.add(id);
      const rawCat = String(nd?.category || nd?.type || 'concept').toLowerCase();
      rawNodes.push({
        id,
        label: String(nd?.label || nd?.name || id),
        category: (['human', 'system', 'device', 'concept', 'memory', 'protocol'].includes(rawCat)
          ? rawCat
          : 'concept') as WorldNode['category'],
        connections: Number(nd?.connections ?? 0),
        lastUpdated: String(nd?.lastUpdated || nd?.last_updated || 'Live'),
      });
    }

    const validEdgesRaw = (worldGraph.edges as any[])
      .map((rawEdge, idx) => {
        const ed = rawEdge?.data ?? rawEdge;
        const source = String(ed?.source ?? '').trim();
        const target = String(ed?.target ?? '').trim();
        if (!source || !target || !seenIds.has(source) || !seenIds.has(target)) return null;
        return {
          id: `${String(ed?.id || 'edge')}-${idx}`,
          source,
          target,
          relation: String(ed?.relation || ed?.label || 'RELATED_TO'),
          weight: Number(ed?.weight ?? 1),
        };
      })
      .filter((e): e is NonNullable<typeof e> => Boolean(e));

    // Calculate degree when backend omits connections
    const degreeMap = new Map<string, number>();
    for (const e of validEdgesRaw) {
      degreeMap.set(e.source, (degreeMap.get(e.source) || 0) + 1);
      degreeMap.set(e.target, (degreeMap.get(e.target) || 0) + 1);
    }
    for (const n of rawNodes) {
      if (!n.connections) {
        n.connections = degreeMap.get(n.id) || 0;
      }
    }

    const MAX_RENDER_NODES = 42;
    const renderNodes =
      rawNodes.length > MAX_RENDER_NODES
        ? [...rawNodes]
            .sort((a, b) => (b.connections || 0) - (a.connections || 0))
            .slice(0, MAX_RENDER_NODES)
        : rawNodes;
    const renderNodeIds = new Set(renderNodes.map((n) => n.id));
    const renderEdges = validEdgesRaw
      .filter((e) => renderNodeIds.has(e.source) && renderNodeIds.has(e.target))
      .slice(0, 90);

    setRenderedCount(renderNodes.length);

    const cyElements = [
      ...renderNodes.map((n) => ({
        data: {
          id: n.id,
          label: n.label,
          category: n.category,
          connections: n.connections,
        },
      })),
      ...renderEdges.map((e) => ({
        data: {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.relation,
          weight: e.weight,
        },
      })),
    ];

    const showEdgeLabels = renderEdges.length <= 24;

    const cy = cytoscape({
      container: containerRef.current,
      elements: cyElements,
      style: [
        {
          selector: 'node[label]',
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
            'width': 30,
            'height': 30,
            'overlay-opacity': 0,
          },
        },
        {
          selector: 'node[category = "human"]',
          style: {
            'background-color': '#b45309',
            'border-color': '#fbbf24',
            'border-width': 2.5,
            'width': 40,
            'height': 40,
          },
        },
        {
          selector: 'node[category = "system"]',
          style: {
            'background-color': '#0d9488',
            'border-color': '#00f0ff',
            'border-width': 2,
            'width': 34,
            'height': 34,
          },
        },
        {
          selector: 'node[category = "device"]',
          style: {
            'background-color': '#1d4ed8',
            'border-color': '#60a5fa',
            'border-width': 2,
            'width': 28,
            'height': 28,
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
            'width': 1.3,
            'line-color': 'rgba(0, 240, 255, 0.42)',
            'target-arrow-color': '#00f0ff',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
          },
        },
        ...(showEdgeLabels
          ? [
              {
                selector: 'edge[label]',
                style: {
                  'label': 'data(label)',
                  'font-size': '8px',
                  'font-family': 'Roboto Mono, monospace',
                  'color': '#cbd5e1',
                  'text-rotation': 'autorotate' as const,
                  'text-background-opacity': 0.9,
                  'text-background-color': '#04080e',
                  'text-background-padding': '2px',
                },
              },
            ]
          : []),
      ],
      layout:
        renderNodes.length <= 42
          ? ({
              name: 'cose',
              animate: false,
              numIter: 80,
              padding: 22,
              componentSpacing: 40,
              nodeRepulsion: () => 5000,
              idealEdgeLength: () => 85,
            } as any)
          : {
              name: 'concentric',
              animate: false,
              padding: 22,
            },
      userZoomingEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: false,
    });

    cy.on('tap', 'node', (evt) => {
      const nodeData = evt.target.data();
      const entity = renderNodes.find((n) => n.id === nodeData.id);
      if (entity) setSelectedEntity(entity);
    });

    cyRef.current = cy;

    let destroyed = false;
    let resizeRaf = 0;

    // Center and fit properly after container bounds calculate
    const timer = setTimeout(() => {
      if (destroyed || cy.destroyed()) return;
      try {
        cy.resize();
        cy.fit(undefined, 18);
        cy.center();
      } catch {}
    }, 80);

    const resizeObserver = new ResizeObserver(() => {
      if (destroyed) return;
      if (resizeRaf) cancelAnimationFrame(resizeRaf);
      resizeRaf = requestAnimationFrame(() => {
        if (destroyed || cy.destroyed()) return;
        try {
          cy.resize();
          cy.fit(undefined, 18);
        } catch {}
      });
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      destroyed = true;
      clearTimeout(timer);
      if (resizeRaf) cancelAnimationFrame(resizeRaf);
      resizeObserver.disconnect();
      if (!cy.destroyed()) {
        cy.destroy();
      }
      if (cyRef.current === cy) {
        cyRef.current = null;
      }
    };
  }, [worldGraph]);

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.25);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.8);
  const handleReset = () => cyRef.current?.fit(undefined, 18);

  const totalEntities = worldGraph?.entitiesCount || renderedCount || 12;

  return (
    <div className="h-full flex flex-col space-y-2.5 relative font-mono">
      {/* Top Controls Bar */}
      <div className="flex items-center justify-between z-10 select-none">
        <div className="flex items-center space-x-2 text-[10px] text-slate-400">
          <Database className="w-3.5 h-3.5 text-teal-glow" />
          <span>
            Nodes: <strong className="text-teal-300">{totalEntities}</strong>
            {totalEntities > renderedCount && renderedCount > 0 ? ` (${renderedCount} hubs)` : ''}
          </span>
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
