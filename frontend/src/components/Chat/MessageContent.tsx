import React, { useMemo, useState } from 'react';
import {
  Copy,
  CheckCheck,
  Code2,
  ExternalLink,
  Play,
  EyeOff,
  Gamepad2,
  Eye,
  GitBranch,
} from 'lucide-react';
import { copyTextToClipboard } from '../../utils/clipboard';
import { sound } from '../../services/soundEngine';
import { useFridayStore } from '../../store/useFridayStore';

interface Segment {
  type: 'text' | 'code';
  content: string;
  language?: string;
}

function parseContentSegments(raw: string): Segment[] {
  if (!raw) return [];

  const segments: Segment[] = [];
  const fenceRegex = /```([a-zA-Z0-9_+-]*)[ \t]*\r?\n([\s\S]*?)```/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = fenceRegex.exec(raw)) !== null) {
    if (match.index > lastIndex) {
      const textPart = raw.slice(lastIndex, match.index);
      if (textPart.trim()) {
        segments.push({ type: 'text', content: textPart.replace(/^\n+|\n+$/g, '') });
      }
    }
    segments.push({
      type: 'code',
      language: (match[1] || 'code').toLowerCase(),
      content: match[2].replace(/\n$/, ''),
    });
    lastIndex = fenceRegex.lastIndex;
  }

  if (lastIndex < raw.length) {
    const remaining = raw.slice(lastIndex);
    const openFenceMatch = remaining.match(/^([\s\S]*?)```([a-zA-Z0-9_+-]*)[ \t]*\r?\n([\s\S]+)$/);
    if (openFenceMatch) {
      if (openFenceMatch[1].trim()) {
        segments.push({ type: 'text', content: openFenceMatch[1].replace(/^\n+|\n+$/g, '') });
      }
      segments.push({
        type: 'code',
        language: (openFenceMatch[2] || 'code').toLowerCase(),
        content: openFenceMatch[3].replace(/\n$/, ''),
      });
    } else if (remaining.trim()) {
      segments.push({ type: 'text', content: remaining.replace(/^\n+|\n+$/g, '') });
    }
  }

  return segments;
}

function formatLatexMath(expr: string): string {
  const greekMap: Record<string, string> = {
    '\\alpha': 'α', '\\beta': 'β', '\\gamma': 'γ', '\\delta': 'δ', '\\epsilon': 'ε',
    '\\theta': 'θ', '\\lambda': 'λ', '\\mu': 'μ', '\\pi': 'π', '\\sigma': 'σ',
    '\\phi': 'φ', '\\omega': 'ω', '\\Sigma': 'Σ', '\\Pi': 'Π', '\\Delta': 'Δ',
    '\\Omega': 'Ω', '\\infty': '∞', '\\le': '≤', '\\ge': '≥', '\\neq': '≠',
    '\\approx': '≈', '\\times': '×', '\\cdot': '·', '\\div': '÷', '\\pm': '±',
    '\\to': '→', '\\rightarrow': '→', '\\leftarrow': '←', '\\leftrightarrow': '↔',
    '\\sqrt': '√', '\\int': '∫', '\\sum': '∑', '\\prod': '∏',
  };
  let out = expr.trim();
  out = out.replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1)/($2)');
  for (const [tex, uni] of Object.entries(greekMap)) {
    out = out.split(tex).join(uni);
  }
  out = out.replace(/\\([a-zA-Z]+)/g, '$1');
  return out;
}

function renderFormattedTextChunk(text: string, keyPrefix: string): React.ReactNode[] {
  // Handle markdown links [label](url), display/inline math $$...$$ / $...$ / \(...\), `code`, **bold**, *italic*, and bare URLs
  const tokenRegex =
    /(\$\$[^$]+\$\$|\$[^$\n]+\$|\\\([^)]+\\\)|\[[^\]]+\]\((?:https?|file):\/\/[^)\s]+\)|`[^`\n]+`|\*\*[^*\n]+\*\*|\*[^*\n]+\*|https?:\/\/[^\s<>`'")]+)/g;
  const nodes: React.ReactNode[] = [];
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let partIdx = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      nodes.push(
        <React.Fragment key={`${keyPrefix}-t-${partIdx++}`}>
          {text.slice(lastIdx, match.index)}
        </React.Fragment>
      );
    }

    const tok = match[0];
    if (tok.startsWith('$$') && tok.endsWith('$$') && tok.length > 4) {
      nodes.push(
        <span
          key={`${keyPrefix}-dm-${partIdx++}`}
          className="block my-1.5 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-cyan-500/25 font-mono text-[12px] text-cyan-200 text-center"
        >
          {formatLatexMath(tok.slice(2, -2))}
        </span>
      );
    } else if (
      (tok.startsWith('$') && tok.endsWith('$') && tok.length > 2) ||
      (tok.startsWith('\\(') && tok.endsWith('\\)') && tok.length > 4)
    ) {
      const inner = tok.startsWith('$') ? tok.slice(1, -1) : tok.slice(2, -2);
      nodes.push(
        <span
          key={`${keyPrefix}-im-${partIdx++}`}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-900/80 border border-cyan-500/20 font-mono text-[11.5px] text-cyan-200"
        >
          {formatLatexMath(inner)}
        </span>
      );
    } else if (tok.startsWith('`') && tok.endsWith('`') && tok.length > 2) {
      nodes.push(
        <code
          key={`${keyPrefix}-c-${partIdx++}`}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-900/90 border border-teal-glow/20 text-teal-300 font-mono text-[11px] select-text cursor-text"
        >
          {tok.slice(1, -1)}
        </code>
      );
    } else if (tok.startsWith('**') && tok.endsWith('**') && tok.length > 4) {
      nodes.push(
        <strong key={`${keyPrefix}-b-${partIdx++}`} className="font-bold text-slate-100">
          {tok.slice(2, -2)}
        </strong>
      );
    } else if (tok.startsWith('*') && tok.endsWith('*') && tok.length > 2) {
      nodes.push(
        <em key={`${keyPrefix}-i-${partIdx++}`} className="italic text-teal-200/90">
          {tok.slice(1, -1)}
        </em>
      );
    } else if (tok.startsWith('[')) {
      const m = tok.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (m) {
        nodes.push(
          <a
            key={`${keyPrefix}-ml-${partIdx++}`}
            href={m[2]}
            target="_blank"
            rel="noreferrer"
            className="text-cyan-300 hover:text-teal-glow underline underline-offset-2 font-medium"
          >
            {m[1]}
          </a>
        );
      } else {
        nodes.push(<React.Fragment key={`${keyPrefix}-raw-${partIdx++}`}>{tok}</React.Fragment>);
      }
    } else if (/^https?:\/\//i.test(tok)) {
      nodes.push(
        <a
          key={`${keyPrefix}-u-${partIdx++}`}
          href={tok}
          target="_blank"
          rel="noreferrer"
          className="text-cyan-300 hover:text-teal-glow underline underline-offset-2 font-mono text-[11.5px]"
        >
          {tok}
        </a>
      );
    }
    lastIdx = tokenRegex.lastIndex;
  }

  if (lastIdx < text.length) {
    nodes.push(
      <React.Fragment key={`${keyPrefix}-tail-${partIdx}`}>{text.slice(lastIdx)}</React.Fragment>
    );
  }
  return nodes;
}

const ALERT_STYLES: Record<string, { border: string; bg: string; title: string }> = {
  NOTE: { border: 'border-cyan-400/50', bg: 'bg-cyan-950/35', title: 'text-cyan-300' },
  TIP: { border: 'border-emerald-400/50', bg: 'bg-emerald-950/35', title: 'text-emerald-300' },
  IMPORTANT: { border: 'border-indigo-400/50', bg: 'bg-indigo-950/35', title: 'text-indigo-300' },
  WARNING: { border: 'border-amber-400/50', bg: 'bg-amber-950/35', title: 'text-amber-300' },
  CAUTION: { border: 'border-red-400/50', bg: 'bg-red-950/35', title: 'text-red-300' },
};

function RichMarkdownText({ content }: { content: string }) {
  const blocks = useMemo(() => {
    const lines = content.split(/\r?\n/);
    const out: React.ReactNode[] = [];
    let i = 0;
    let keyIdx = 0;

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed) {
        i += 1;
        continue;
      }

      // 1. Horizontal Rule
      if (/^(?:---|\*\*\*|___)$/.test(trimmed)) {
        out.push(<hr key={`hr-${keyIdx++}`} className="border-slate-700/70 my-2" />);
        i += 1;
        continue;
      }

      // 2. Headings (# / ## / ### / ####)
      const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
      if (hMatch) {
        const level = hMatch[1].length;
        const cls =
          level === 1
            ? 'text-[14px] font-bold text-teal-glow tracking-wide mt-2 mb-1 border-b border-teal-glow/20 pb-1'
            : level === 2
            ? 'text-[13px] font-bold text-cyan-300 mt-1.5 mb-1'
            : 'text-[12.5px] font-bold text-slate-100 mt-1 mb-0.5';
        out.push(
          <div key={`h-${keyIdx++}`} className={cls}>
            {renderFormattedTextChunk(hMatch[2], `hd-${keyIdx}`)}
          </div>
        );
        i += 1;
        continue;
      }

      // 3. GitHub Callout Alerts & Blockquotes (> [!NOTE] ...)
      if (trimmed.startsWith('>')) {
        const quoteLines: string[] = [];
        while (i < lines.length && lines[i].trim().startsWith('>')) {
          quoteLines.push(lines[i].trim().replace(/^>\s?/, ''));
          i += 1;
        }
        const first = quoteLines[0] || '';
        const alertMatch = first.match(/^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$/i);
        if (alertMatch) {
          const kind = alertMatch[1].toUpperCase();
          const st = ALERT_STYLES[kind] || ALERT_STYLES.NOTE;
          const bodyLines = [alertMatch[2], ...quoteLines.slice(1)].filter(Boolean);
          out.push(
            <div
              key={`alert-${keyIdx++}`}
              className={`my-1.5 px-3 py-2 rounded-lg border-l-4 ${st.border} ${st.bg} text-[11.5px] space-y-1`}
            >
              <div className={`font-mono font-bold text-[10px] tracking-wider ${st.title}`}>
                {kind}
              </div>
              <div className="text-slate-200 whitespace-pre-wrap">
                {renderFormattedTextChunk(bodyLines.join('\n'), `al-${keyIdx}`)}
              </div>
            </div>
          );
        } else {
          out.push(
            <blockquote
              key={`bq-${keyIdx++}`}
              className="my-1.5 pl-3 border-l-2 border-teal-glow/40 text-slate-300 italic text-[12px]"
            >
              {renderFormattedTextChunk(quoteLines.join('\n'), `bqt-${keyIdx}`)}
            </blockquote>
          );
        }
        continue;
      }

      // 4. Markdown Table
      if (
        trimmed.includes('|') &&
        i + 1 < lines.length &&
        /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])
      ) {
        const splitRow = (row: string) =>
          row
            .trim()
            .replace(/^\|/, '')
            .replace(/\|$/, '')
            .split('|')
            .map((cell) => cell.trim());

        const headers = splitRow(line);
        i += 2; // skip header & separator row
        const bodyRows: string[][] = [];
        while (i < lines.length && lines[i].trim().includes('|')) {
          bodyRows.push(splitRow(lines[i]));
          i += 1;
        }
        out.push(
          <div
            key={`tbl-${keyIdx++}`}
            className="my-2 overflow-x-auto rounded-lg border border-teal-glow/20 bg-slate-950/70"
          >
            <table className="w-full text-left border-collapse text-[11.5px]">
              <thead>
                <tr className="bg-slate-900/90 border-b border-teal-glow/20">
                  {headers.map((h, hi) => (
                    <th key={hi} className="px-2.5 py-1.5 font-mono font-bold text-teal-300">
                      {renderFormattedTextChunk(h, `th-${keyIdx}-${hi}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {bodyRows.map((row, ri) => (
                  <tr
                    key={ri}
                    className="border-b border-slate-800/70 last:border-b-0 hover:bg-slate-900/40"
                  >
                    {headers.map((_, ci) => (
                      <td key={ci} className="px-2.5 py-1.5 text-slate-200 align-top">
                        {renderFormattedTextChunk(row[ci] ?? '', `td-${keyIdx}-${ri}-${ci}`)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        continue;
      }

      // 5. Lists (- item / * item / 1. item)
      const isBullet = /^[-*]\s+/.test(trimmed);
      const isOrdered = /^\d+\.\s+/.test(trimmed);
      if (isBullet || isOrdered) {
        const items: string[] = [];
        while (
          i < lines.length &&
          (isBullet ? /^\s*[-*]\s+/.test(lines[i]) : /^\s*\d+\.\s+/.test(lines[i]))
        ) {
          items.push(
            lines[i].trim().replace(isBullet ? /^[-*]\s+/ : /^\d+\.\s+/, '')
          );
          i += 1;
        }
        const ListTag = isOrdered ? 'ol' : 'ul';
        out.push(
          <ListTag
            key={`list-${keyIdx++}`}
            className={`my-1 pl-5 space-y-0.5 ${isOrdered ? 'list-decimal' : 'list-disc'} text-slate-200`}
          >
            {items.map((it, idx) => (
              <li key={idx} className="leading-relaxed">
                {renderFormattedTextChunk(it, `li-${keyIdx}-${idx}`)}
              </li>
            ))}
          </ListTag>
        );
        continue;
      }

      // 6. Standard paragraph block
      const paraLines: string[] = [line];
      i += 1;
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^(#{1,4}\s+|>\s?|[-*]\s+|\d+\.\s+|---|\*\*\*|___)/.test(lines[i].trim()) &&
        !(
          lines[i].includes('|') &&
          i + 1 < lines.length &&
          /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])
        )
      ) {
        paraLines.push(lines[i]);
        i += 1;
      }
      out.push(
        <p key={`p-${keyIdx++}`} className="whitespace-pre-wrap leading-relaxed">
          {renderFormattedTextChunk(paraLines.join('\n'), `pr-${keyIdx}`)}
        </p>
      );
    }

    return out;
  }, [content]);

  return (
    <div className="space-y-1.5 select-text cursor-text selection:bg-teal-500 selection:text-black">
      {blocks}
    </div>
  );
}

interface MermaidNode {
  id: string;
  label: string;
}

interface MermaidEdge {
  from: string;
  to: string;
  label: string;
}

function parseMermaidGraph(code: string): { nodes: MermaidNode[]; edges: MermaidEdge[] } {
  const nodesMap = new Map<string, MermaidNode>();
  const edges: MermaidEdge[] = [];

  const cleanNode = (raw: string): { id: string; label: string } => {
    const trimmed = raw.trim();
    const m = trimmed.match(/^([A-Za-z0-9_-]+)\s*(?:\["?([^"\]]+)"?\]|\("?([^")]+)"?\)|\{\{?"?([^"}]+)"?\}?\})?/);
    if (!m) return { id: trimmed.replace(/\W+/g, '_') || 'N', label: trimmed };
    const id = m[1];
    const label = (m[2] || m[3] || m[4] || id).trim();
    return { id, label };
  };

  for (const lineRaw of code.split(/\r?\n/)) {
    const line = lineRaw.trim().replace(/;$/, '');
    if (
      !line ||
      line.startsWith('%%') ||
      /^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram|subgraph|end|direction)\b/i.test(line)
    ) {
      continue;
    }

    const edgeMatch = line.match(
      /^(.+?)\s*(?:--+>|==+>|-.+->|--\s*([^->|]+?)\s*-->|-->\|([^|]+)\|)\s*(.+)$/
    );
    if (edgeMatch) {
      const n1 = cleanNode(edgeMatch[1]);
      const n2 = cleanNode(edgeMatch[4]);
      const edgeLabel = (edgeMatch[2] || edgeMatch[3] || '').trim();
      if (!nodesMap.has(n1.id)) nodesMap.set(n1.id, n1);
      else if (n1.label !== n1.id) nodesMap.set(n1.id, n1);
      if (!nodesMap.has(n2.id)) nodesMap.set(n2.id, n2);
      else if (n2.label !== n2.id) nodesMap.set(n2.id, n2);
      edges.push({ from: n1.id, to: n2.id, label: edgeLabel });
      continue;
    }

    const seqMatch = line.match(/^([A-Za-z0-9_-]+)\s*->>?\+?\s*([A-Za-z0-9_-]+)\s*:\s*(.+)$/);
    if (seqMatch) {
      const from = seqMatch[1];
      const to = seqMatch[2];
      if (!nodesMap.has(from)) nodesMap.set(from, { id: from, label: from });
      if (!nodesMap.has(to)) nodesMap.set(to, { id: to, label: to });
      edges.push({ from, to, label: seqMatch[3].trim() });
    }
  }

  return { nodes: Array.from(nodesMap.values()), edges };
}

function MermaidDiagramPreview({ code }: { code: string }) {
  const { nodes, edges } = useMemo(() => parseMermaidGraph(code), [code]);
  if (nodes.length === 0) {
    return (
      <div className="p-3 text-[11px] text-slate-400 font-mono">
        Mermaid diagram parsed as raw specification (no graph edges detected).
      </div>
    );
  }

  const cols = Math.min(4, Math.max(1, Math.ceil(Math.sqrt(nodes.length))));
  const nodeW = 156;
  const nodeH = 44;
  const gapX = 52;
  const gapY = 48;
  const pad = 24;

  const positions = new Map<string, { x: number; y: number }>();
  nodes.forEach((n, idx) => {
    const col = idx % cols;
    const row = Math.floor(idx / cols);
    positions.set(n.id, {
      x: pad + col * (nodeW + gapX),
      y: pad + row * (nodeH + gapY),
    });
  });

  const rows = Math.ceil(nodes.length / cols);
  const svgW = pad * 2 + cols * nodeW + Math.max(0, cols - 1) * gapX;
  const svgH = pad * 2 + rows * nodeH + Math.max(0, rows - 1) * gapY;

  return (
    <div className="p-3 bg-slate-950/90 overflow-x-auto">
      <svg
        width={svgW}
        height={svgH}
        viewBox={`0 0 ${svgW} ${svgH}`}
        className="mx-auto block"
      >
        <defs>
          <marker
            id="friday-mermaid-arrow"
            markerWidth="8"
            markerHeight="8"
            refX="7"
            refY="4"
            orient="auto"
          >
            <path d="M0,0 L8,4 L0,8 Z" fill="#14b8a6" />
          </marker>
        </defs>
        {edges.map((e, idx) => {
          const p1 = positions.get(e.from);
          const p2 = positions.get(e.to);
          if (!p1 || !p2) return null;
          const x1 = p1.x + nodeW / 2;
          const y1 = p1.y + nodeH / 2;
          const x2 = p2.x + nodeW / 2;
          const y2 = p2.y + nodeH / 2;
          const mx = (x1 + x2) / 2;
          const my = (y1 + y2) / 2;
          return (
            <g key={idx}>
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke="#14b8a6"
                strokeOpacity="0.65"
                strokeWidth="1.6"
                markerEnd="url(#friday-mermaid-arrow)"
              />
              {e.label && (
                <text
                  x={mx}
                  y={my - 5}
                  textAnchor="middle"
                  fill="#67e8f9"
                  fontSize="9.5"
                  fontFamily="monospace"
                >
                  {e.label.slice(0, 20)}
                </text>
              )}
            </g>
          );
        })}
        {nodes.map((n) => {
          const p = positions.get(n.id)!;
          return (
            <g key={n.id}>
              <rect
                x={p.x}
                y={p.y}
                width={nodeW}
                height={nodeH}
                rx={8}
                fill="#0f172a"
                stroke="#2dd4bf"
                strokeOpacity="0.7"
                strokeWidth="1.4"
              />
              <text
                x={p.x + nodeW / 2}
                y={p.y + nodeH / 2 + 4}
                textAnchor="middle"
                fill="#e2e8f0"
                fontSize="11"
                fontFamily="monospace"
              >
                {n.label.slice(0, 20)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

interface CodeBlockProps {
  code: string;
  language?: string;
  title?: string;
  className?: string;
}

export const CodeBlock: React.FC<CodeBlockProps> = ({
  code,
  language = 'code',
  title,
  className = '',
}) => {
  const [copied, setCopied] = useState(false);
  const [showInlinePreview, setShowInlinePreview] = useState(false);
  const [showWidgetPreview, setShowWidgetPreview] = useState(false);
  const [widgetTall, setWidgetTall] = useState(false);
  const [showMermaidCode, setShowMermaidCode] = useState(false);
  const setTab = useFridayStore((s) => s.setTab);
  const langLower = (language || '').toLowerCase();
  const isHtmlOrSvg = langLower === 'html' || langLower === 'htm' || langLower === 'svg';
  const isMermaid = langLower === 'mermaid';

  const liveUrlMatch = code.match(/http:\/\/(?:127\.0\.0\.1|localhost):\d+[^\s)"'`]*/);
  const liveUrl = liveUrlMatch ? liveUrlMatch[0] : null;

  const widgetSrcDoc = useMemo(() => {
    if (!isHtmlOrSvg) return '';
    if (langLower === 'svg' || /^\s*<svg[\s>]/i.test(code)) {
      return `<!DOCTYPE html><html><body style="margin:0;padding:12px;background:#020617;color:#e2e8f0;display:flex;align-items:center;justify-content:center;font-family:sans-serif;">${code}</body></html>`;
    }
    return code;
  }, [code, isHtmlOrSvg, langLower]);

  const handleCopyCode = async (e: React.MouseEvent) => {
    e.stopPropagation();
    const ok = await copyTextToClipboard(code);
    if (ok) {
      sound.playClick();
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div
      className={`my-2.5 rounded-xl bg-slate-950/90 border border-teal-glow/20 overflow-hidden shadow-md ${className}`}
    >
      <div className="px-3 py-1.5 bg-slate-900/90 border-b border-teal-glow/15 flex items-center justify-between select-none gap-2 flex-wrap">
        <div className="flex items-center space-x-1.5 text-[10px] font-mono text-teal-300/90 uppercase tracking-wider">
          {isMermaid ? <GitBranch className="w-3.5 h-3.5 text-teal-glow" /> : <Code2 className="w-3.5 h-3.5 text-teal-glow" />}
          <span>{title || language || 'CODE'}</span>
        </div>
        <div className="flex items-center space-x-1.5">
          {isMermaid && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setShowMermaidCode((v) => !v);
              }}
              className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-teal-500/20 hover:bg-teal-500/30 border border-teal-glow/40 text-teal-200 text-[10px] font-mono font-bold cursor-pointer"
            >
              <Eye className="w-3 h-3" />
              <span>{showMermaidCode ? 'Render Diagram' : 'View Source'}</span>
            </button>
          )}
          {isHtmlOrSvg && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setShowWidgetPreview((v) => !v);
              }}
              className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-indigo-500/20 hover:bg-indigo-500/30 border border-indigo-400/40 text-indigo-200 text-[10px] font-mono font-bold cursor-pointer"
            >
              {showWidgetPreview ? <EyeOff className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              <span>{showWidgetPreview ? 'Hide Widget' : 'Render Widget'}</span>
            </button>
          )}
          {liveUrl && (
            <>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setShowInlinePreview((v) => !v);
                }}
                className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/40 text-cyan-200 text-[10px] font-mono font-bold cursor-pointer"
              >
                {showInlinePreview ? <EyeOff className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                <span>{showInlinePreview ? 'Hide Stage' : 'Play Inline'}</span>
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setTab('artifacts');
                }}
                title="Open App & Game Studio"
                className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-slate-800 hover:bg-teal-500/20 border border-slate-700 text-teal-300 text-[10px] font-mono cursor-pointer"
              >
                <Gamepad2 className="w-3 h-3" />
                <span>Studio</span>
              </button>
              <a
                href={liveUrl}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 text-[10px] font-mono font-bold"
              >
                <ExternalLink className="w-3 h-3" />
                <span>Open Live</span>
              </a>
            </>
          )}
          <button
            type="button"
            onClick={handleCopyCode}
            title="Copy code"
            className="flex items-center space-x-1 px-2 py-0.5 rounded-md bg-slate-800/80 hover:bg-teal-500/20 border border-slate-700 hover:border-teal-glow/40 text-slate-300 hover:text-teal-glow text-[10px] font-mono transition-all cursor-pointer"
          >
            {copied ? (
              <>
                <CheckCheck className="w-3 h-3 text-emerald-400" />
                <span className="text-emerald-400 font-semibold">Copied!</span>
              </>
            ) : (
              <>
                <Copy className="w-3 h-3" />
                <span>Copy Code</span>
              </>
            )}
          </button>
        </div>
      </div>

      {liveUrl && showInlinePreview && (
        <div className="border-b border-teal-glow/20 bg-black p-1.5">
          <iframe
            src={liveUrl}
            title="FRIDAY Chat Inline Live Preview"
            className="w-full h-[360px] rounded border border-slate-800 bg-slate-950"
          />
        </div>
      )}

      {isHtmlOrSvg && showWidgetPreview && (
        <div className="border-b border-teal-glow/20 bg-slate-950 p-1.5 space-y-1">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => setWidgetTall((v) => !v)}
              className="px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-[9px] text-cyan-300 font-mono"
            >
              {widgetTall ? 'Compact Height' : 'Expand Widget Stage'}
            </button>
          </div>
          <iframe
            sandbox="allow-scripts"
            srcDoc={widgetSrcDoc}
            title="FRIDAY Interactive HTML Widget Preview"
            className={`w-full rounded border border-slate-800 bg-slate-950 transition-all ${widgetTall ? 'h-[520px]' : 'h-[280px]'}`}
          />
        </div>
      )}

      {isMermaid && !showMermaidCode ? (
        <MermaidDiagramPreview code={code} />
      ) : (
        <pre className="p-3 overflow-x-auto text-emerald-300 font-mono text-[11.5px] leading-relaxed select-text cursor-text selection:bg-teal-500 selection:text-black">
          <code className="select-text cursor-text">{code}</code>
        </pre>
      )}
    </div>
  );
};

interface MessageContentProps {
  content: string;
  className?: string;
}

export const MessageContent: React.FC<MessageContentProps> = ({ content, className = '' }) => {
  const segments = parseContentSegments(content);

  if (segments.length === 0) {
    return (
      <div className={`whitespace-pre-wrap select-text cursor-text leading-relaxed ${className}`}>
        {content}
      </div>
    );
  }

  return (
    <div className={`space-y-2 select-text cursor-text ${className}`}>
      {segments.map((seg, i) =>
        seg.type === 'code' ? (
          <CodeBlock key={i} code={seg.content} language={seg.language} />
        ) : (
          <RichMarkdownText key={i} content={seg.content} />
        )
      )}
    </div>
  );
};
