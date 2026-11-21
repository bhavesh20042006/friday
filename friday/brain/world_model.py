"""
FRIDAY World Model -- Relational Knowledge Graph with Temporal Awareness.

Implements an ontological knowledge graph backed by NetworkX and SQLite persistence.
Tracks entities, relationships, multi-hop inferences, and temporal validity
(distinguishing past states from current ongoing states).
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("world_model")

_WORLD_DB_PATH = DATA_DIR / "world_model.db"


@dataclass
class EntityNode:
    """Represents an entity in the FRIDAY World Model."""
    id: str  # unique canonical identifier, e.g. "bhavesh", "project_x"
    name: str  # human readable label, e.g. "Bhavesh Khullar", "Project X"
    entity_type: str  # person, project, technology, concept, event, preference, hardware, file
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RelationshipEdge:
    """Represents a directional, typed relationship with temporal validity."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    source: str = ""
    relation_type: str = ""  # e.g. OPERATOR_OF, PREFERS, USES, SIMILAR_TO, WORKED_ON
    target: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)
    weight: float = 1.0  # confidence score
    valid_from: float = field(default_factory=time.time)
    valid_to: Optional[float] = None  # None indicates currently active
    is_current: bool = True  # True if state is ongoing, False if historical
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class WorldModel:
    """
    FRIDAY's World Model:
    Combines an in-memory NetworkX MultiDiGraph for high-speed multi-hop reasoning
    with an SQLite relational database for permanent transactional persistence.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or _WORLD_DB_PATH
        self.graph = nx.MultiDiGraph()
        self._init_db()
        self._load_graph()
        self._seed_foundational_world()
        log.info(f"World Model initialized | Nodes: {self.graph.number_of_nodes()} | Edges: {self.graph.number_of_edges()}")

    def _init_db(self):
        """Create database tables for nodes and temporal edges."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS entity_nodes (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    properties TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS relationship_edges (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    relation_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    properties TEXT NOT NULL,
                    weight REAL NOT NULL,
                    valid_from REAL NOT NULL,
                    valid_to REAL,
                    is_current INTEGER NOT NULL,
                    timestamp REAL NOT NULL,
                    FOREIGN KEY(source) REFERENCES entity_nodes(id),
                    FOREIGN KEY(target) REFERENCES entity_nodes(id)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_edge_source ON relationship_edges(source)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_edge_target ON relationship_edges(target)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_edge_current ON relationship_edges(is_current)")
            conn.commit()

    def _load_graph(self):
        """Load persistent nodes and edges into NetworkX."""
        self.graph.clear()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, entity_type, properties, created_at, updated_at FROM entity_nodes")
            for row in cursor.fetchall():
                node_id, name, entity_type, props_json, created_at, updated_at = row
                try:
                    props = json.loads(props_json)
                except Exception:
                    props = {}
                self.graph.add_node(
                    node_id,
                    name=name,
                    entity_type=entity_type,
                    properties=props,
                    created_at=created_at,
                    updated_at=updated_at
                )

            cursor.execute("""
                SELECT id, source, relation_type, target, properties, weight, valid_from, valid_to, is_current, timestamp
                FROM relationship_edges
            """)
            for row in cursor.fetchall():
                eid, src, rel, tgt, props_json, weight, valid_from, valid_to, is_curr, ts = row
                try:
                    props = json.loads(props_json)
                except Exception:
                    props = {}
                self.graph.add_edge(
                    src,
                    tgt,
                    key=eid,
                    relation_type=rel,
                    properties=props,
                    weight=weight,
                    valid_from=valid_from,
                    valid_to=valid_to,
                    is_current=bool(is_curr),
                    timestamp=ts
                )

    def _seed_foundational_world(self):
        """Seed core facts regarding Bhavesh and FRIDAY if empty."""
        if not self.has_entity("bhavesh"):
            self.add_entity(
                entity_id="bhavesh",
                name="Bhavesh Khullar",
                entity_type="person",
                properties={"role": "Sole Operator & Architect", "primary_user": True}
            )
        if not self.has_entity("friday"):
            self.add_entity(
                entity_id="friday",
                name="F.R.I.D.A.Y.",
                entity_type="ai_system",
                properties={"role": "Autonomous Hybrid Assistant", "architecture": "AGICore + LangGraph"}
            )
        if not self.has_entity("teal"):
            self.add_entity(
                entity_id="teal",
                name="Teal",
                entity_type="preference",
                properties={"category": "color", "aesthetic": "clean minimal visual harmony"}
            )
        if not self.has_entity("rtx_4050"):
            self.add_entity(
                entity_id="rtx_4050",
                name="NVIDIA GeForce RTX 4050 Laptop GPU",
                entity_type="hardware",
                properties={"vram_gb": 6, "compute": "CUDA", "optimized_model": "dolphin-llama3:8b"}
            )

        # Seed relationships
        self.add_relationship(
            source="bhavesh",
            relation_type="OPERATOR_OF",
            target="friday",
            properties={"loyalty": 1.0, "clearance": "LIMITLESS"},
            is_current=True
        )
        self.add_relationship(
            source="bhavesh",
            relation_type="PREFERS",
            target="teal",
            properties={"priority": "absolute_favorite"},
            is_current=True
        )
        self.add_relationship(
            source="friday",
            relation_type="RUNS_ON_HARDWARE",
            target="rtx_4050",
            properties={"inference": "accelerated"},
            is_current=True
        )

    # =========================================================================
    # ENTITY CRUD
    # =========================================================================
    def has_entity(self, entity_id: str) -> bool:
        return self.graph.has_node(entity_id.lower())

    def add_entity(
        self,
        entity_id: str,
        name: str,
        entity_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> EntityNode:
        """Add or update an entity node in the World Model."""
        cid = entity_id.lower().strip().replace(" ", "_")
        now = time.time()
        props = properties or {}

        if self.graph.has_node(cid):
            # Update existing
            existing = self.graph.nodes[cid]
            updated_props = {**existing.get("properties", {}), **props}
            created_at = existing.get("created_at", now)
            self.graph.nodes[cid].update({
                "name": name,
                "entity_type": entity_type,
                "properties": updated_props,
                "updated_at": now
            })
            node = EntityNode(cid, name, entity_type, updated_props, created_at, now)
        else:
            self.graph.add_node(
                cid,
                name=name,
                entity_type=entity_type,
                properties=props,
                created_at=now,
                updated_at=now
            )
            node = EntityNode(cid, name, entity_type, props, now, now)

        # Persist to SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO entity_nodes (id, name, entity_type, properties, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    entity_type=excluded.entity_type,
                    properties=excluded.properties,
                    updated_at=excluded.updated_at
            """, (node.id, node.name, node.entity_type, json.dumps(node.properties), node.created_at, node.updated_at))
            conn.commit()

        log.debug(f"World Model Node: '{node.id}' ({node.entity_type}) saved.")
        return node

    def get_entity(self, entity_id: str) -> Optional[EntityNode]:
        cid = entity_id.lower().strip().replace(" ", "_")
        if not self.graph.has_node(cid):
            return None
        data = self.graph.nodes[cid]
        return EntityNode(
            id=cid,
            name=data.get("name", cid),
            entity_type=data.get("entity_type", "concept"),
            properties=data.get("properties", {}),
            created_at=data.get("created_at", time.time()),
            updated_at=data.get("updated_at", time.time())
        )

    # =========================================================================
    # RELATIONSHIPS WITH TEMPORAL AWARENESS
    # =========================================================================
    def add_relationship(
        self,
        source: str,
        relation_type: str,
        target: str,
        properties: Optional[Dict[str, Any]] = None,
        weight: float = 1.0,
        is_current: bool = True,
        valid_from: Optional[float] = None,
        valid_to: Optional[float] = None
    ) -> RelationshipEdge:
        """
        Add a directional relationship edge with temporal validity.
        If is_current is True and relation is unique (e.g. CURRENTLY_WORKING_ON),
        it transitions old active edges of the same type to historical (is_current=False).
        """
        src = source.lower().strip().replace(" ", "_")
        tgt = target.lower().strip().replace(" ", "_")
        rel = relation_type.upper().strip().replace(" ", "_")
        props = properties or {}
        now = time.time()
        start_time = valid_from or now

        # Ensure nodes exist
        if not self.has_entity(src):
            self.add_entity(src, source, "concept")
        if not self.has_entity(tgt):
            self.add_entity(tgt, target, "concept")

        # Temporal Transition: If setting a new current state for state-like relations,
        # close out the previous active state
        if is_current and rel in {"CURRENTLY_WORKING_ON", "CURRENT_STATUS", "LOCATED_IN", "PREFERS"}:
            self._deprecate_active_relation(src, rel, tgt, now)

        edge = RelationshipEdge(
            id=str(uuid.uuid4())[:8],
            source=src,
            relation_type=rel,
            target=tgt,
            properties=props,
            weight=weight,
            valid_from=start_time,
            valid_to=valid_to if not is_current else None,
            is_current=is_current,
            timestamp=now
        )

        # Add to NetworkX
        self.graph.add_edge(
            src,
            tgt,
            key=edge.id,
            relation_type=edge.relation_type,
            properties=edge.properties,
            weight=edge.weight,
            valid_from=edge.valid_from,
            valid_to=edge.valid_to,
            is_current=edge.is_current,
            timestamp=edge.timestamp
        )

        # Persist to SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO relationship_edges
                (id, source, relation_type, target, properties, weight, valid_from, valid_to, is_current, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                edge.id, edge.source, edge.relation_type, edge.target,
                json.dumps(edge.properties), edge.weight, edge.valid_from,
                edge.valid_to, int(edge.is_current), edge.timestamp
            ))
            conn.commit()

        log.debug(f"World Model Edge: ({edge.source}) -[{edge.relation_type}]-> ({edge.target}) [current={edge.is_current}]")
        return edge

    def _deprecate_active_relation(self, source: str, relation_type: str, new_target: str, close_time: float):
        """Marks any currently active edge of this relation as historical."""
        if not self.graph.has_node(source):
            return

        for u, v, key, data in list(self.graph.out_edges(source, keys=True, data=True)):
            if data.get("relation_type") == relation_type and data.get("is_current") and v != new_target:
                # Close out this edge
                data["is_current"] = False
                data["valid_to"] = close_time
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE relationship_edges
                        SET is_current = 0, valid_to = ?
                        WHERE id = ?
                    """, (close_time, key))
                    conn.commit()
                log.info(f"Temporal update: ({source})-[:{relation_type}]->({v}) retired as historical.")

    # =========================================================================
    # QUERYING & RELATIONAL INFERENCE
    # =========================================================================
    def get_neighbors(self, entity_id: str, current_only: bool = True) -> List[Dict[str, Any]]:
        """Returns direct outbound and inbound relations for an entity."""
        cid = entity_id.lower().strip().replace(" ", "_")
        if not self.graph.has_node(cid):
            return []

        results = []
        # Outbound
        for _, tgt, key, data in self.graph.out_edges(cid, keys=True, data=True):
            if current_only and not data.get("is_current"):
                continue
            tgt_node = self.graph.nodes.get(tgt, {})
            results.append({
                "direction": "outbound",
                "relationship": data.get("relation_type"),
                "target_id": tgt,
                "target_name": tgt_node.get("name", tgt),
                "target_type": tgt_node.get("entity_type", "concept"),
                "is_current": data.get("is_current"),
                "properties": data.get("properties", {}),
                "valid_from": data.get("valid_from"),
                "valid_to": data.get("valid_to")
            })

        # Inbound
        for src, _, key, data in self.graph.in_edges(cid, keys=True, data=True):
            if current_only and not data.get("is_current"):
                continue
            src_node = self.graph.nodes.get(src, {})
            results.append({
                "direction": "inbound",
                "relationship": data.get("relation_type"),
                "source_id": src,
                "source_name": src_node.get("name", src),
                "source_type": src_node.get("entity_type", "concept"),
                "is_current": data.get("is_current"),
                "properties": data.get("properties", {}),
                "valid_from": data.get("valid_from"),
                "valid_to": data.get("valid_to")
            })

        return results

    def infer_connection(self, entity_a: str, entity_b: str, max_depth: int = 3) -> List[Dict[str, Any]]:
        """
        Multi-hop pathfinding between two entities.
        Finds how Entity A and Entity B are connected in the graph.
        """
        a = entity_a.lower().strip().replace(" ", "_")
        b = entity_b.lower().strip().replace(" ", "_")

        if not self.graph.has_node(a) or not self.graph.has_node(b):
            return []

        undirected = self.graph.to_undirected()
        try:
            paths = list(nx.all_simple_paths(undirected, source=a, target=b, cutoff=max_depth))
        except Exception:
            return []

        inferred = []
        for path in paths[:5]:
            chain = []
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                # Find relation between u and v
                edge_data = None
                direction = "->"
                if self.graph.has_edge(u, v):
                    edge_dict = self.graph.get_edge_data(u, v)
                    edge_data = next(iter(edge_dict.values())) if edge_dict else None
                elif self.graph.has_edge(v, u):
                    edge_dict = self.graph.get_edge_data(v, u)
                    edge_data = next(iter(edge_dict.values())) if edge_dict else None
                    direction = "<-"

                rel = edge_data.get("relation_type", "RELATED_TO") if edge_data else "CONNECTED_TO"
                chain.append({
                    "from": u,
                    "direction": direction,
                    "rel": rel,
                    "to": v
                })
            inferred.append({"path": path, "steps": chain})

        return inferred

    def get_entity_timeline(self, entity_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve chronological history for an entity.
        Returns both historical (valid_to is set) and current edges ordered by time.
        """
        cid = entity_id.lower().strip().replace(" ", "_")
        if not self.graph.has_node(cid):
            return []

        timeline = []
        for u, v, _, data in self.graph.out_edges(cid, keys=True, data=True):
            tgt_node = self.graph.nodes.get(v, {})
            timeline.append({
                "source": u,
                "relation": data.get("relation_type"),
                "target": tgt_node.get("name", v),
                "is_current": data.get("is_current", True),
                "valid_from": data.get("valid_from"),
                "valid_to": data.get("valid_to"),
                "timestamp": data.get("timestamp")
            })

        for u, v, _, data in self.graph.in_edges(cid, keys=True, data=True):
            src_node = self.graph.nodes.get(u, {})
            timeline.append({
                "source": src_node.get("name", u),
                "relation": data.get("relation_type"),
                "target": v,
                "is_current": data.get("is_current", True),
                "valid_from": data.get("valid_from"),
                "valid_to": data.get("valid_to"),
                "timestamp": data.get("timestamp")
            })

        timeline.sort(key=lambda x: x.get("valid_from", 0))
        return timeline

    # =========================================================================
    # RELEVANT CONTEXT SYNTHESIS FOR LLM
    # =========================================================================
    def get_relevant_context(self, text: str) -> str:
        """
        Finds matching nodes mentioned in the query text,
        traverses their 1-hop and 2-hop relations, and returns
        a clean, structured knowledge summary with temporal awareness.
        """
        lowered = text.lower()
        matched_nodes = set()

        for node_id, data in self.graph.nodes(data=True):
            name = data.get("name", node_id).lower()
            if node_id in lowered or name in lowered:
                matched_nodes.add(node_id)

        if not matched_nodes:
            # Fallback to general operator knowledge
            matched_nodes = {"bhavesh", "friday"}

        context_lines = []
        visited_edges = set()

        for node_id in matched_nodes:
            node_data = self.graph.nodes.get(node_id, {})
            name = node_data.get("name", node_id)
            entity_type = node_data.get("entity_type", "entity")
            props = node_data.get("properties", {})
            props_str = f" [Properties: {', '.join(f'{k}={v}' for k, v in props.items())}]" if props else ""
            context_lines.append(f"Entity: {name} ({entity_type}){props_str}")

            # Outbound
            for _, v, key, edge in self.graph.out_edges(node_id, keys=True, data=True):
                if key in visited_edges:
                    continue
                visited_edges.add(key)
                tgt_name = self.graph.nodes.get(v, {}).get("name", v)
                rel = edge.get("relation_type")
                is_curr = edge.get("is_current", True)
                status_str = "CURRENT" if is_curr else "HISTORICAL (PAST)"
                context_lines.append(f"  - [{status_str}] -{rel}-> {tgt_name}")

            # Inbound
            for u, _, key, edge in self.graph.in_edges(node_id, keys=True, data=True):
                if key in visited_edges:
                    continue
                visited_edges.add(key)
                src_name = self.graph.nodes.get(u, {}).get("name", u)
                rel = edge.get("relation_type")
                is_curr = edge.get("is_current", True)
                status_str = "CURRENT" if is_curr else "HISTORICAL (PAST)"
                context_lines.append(f"  - [{status_str}] <-{rel}- {src_name}")

        return "\n".join(context_lines)

    def to_cytoscape_json(self) -> Dict[str, Any]:
        """Export graph for visual rendering in the HUD or UI."""
        nodes = []
        for n, data in self.graph.nodes(data=True):
            nodes.append({
                "data": {
                    "id": n,
                    "label": data.get("name", n),
                    "type": data.get("entity_type", "concept"),
                    "properties": data.get("properties", {})
                }
            })

        edges = []
        for u, v, k, data in self.graph.edges(keys=True, data=True):
            edges.append({
                "data": {
                    "id": k,
                    "source": u,
                    "target": v,
                    "label": data.get("relation_type", "RELATED_TO"),
                    "is_current": data.get("is_current", True),
                    "weight": data.get("weight", 1.0)
                }
            })

        return {"nodes": nodes, "edges": edges}

    def ingest_event_stream(self, event_type: str, source: str, payload: Dict[str, Any]) -> str:
        """
        Dynamically updates the living World Model from real-time streams:
        - 'internet': Research, breaking news, new topics
        - 'iot': Sensor telemetry, smart home devices, GPU/CPU thermals
        - 'experiment': CodeAgent outcomes, test runs, tool outputs
        """
        import uuid
        event_id = f"evt_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        event_name = payload.get("title") or payload.get("description") or f"{event_type.capitalize()} Event"
        
        # Add the event node
        self.add_entity(
            entity_id=event_id,
            name=str(event_name)[:80],
            entity_type="concept" if event_type == "internet" else ("hardware" if event_type == "iot" else "project"),
            properties={
                "stream_type": event_type,
                "source": source,
                "payload": json.dumps(payload)[:500],
                "timestamp": time.time()
            }
        )

        # Connect to source entity if present, or to friday
        target_entity = "friday"
        if "device_id" in payload and self.has_entity(payload["device_id"]):
            target_entity = payload["device_id"]
        elif "target" in payload and self.has_entity(payload["target"]):
            target_entity = payload["target"]

        relation = "RECEIVED_TELEMETRY" if event_type == "iot" else ("LEARNED_FROM" if event_type == "internet" else "PRODUCED_OUTCOME")
        self.add_relationship(source=target_entity, relation_type=relation, target=event_id)
        log.debug(f"World Model ingested live stream event: [{event_type}] {event_name[:50]}")
        return event_id

    def simulate_action_impact(self, proposed_action: str) -> Dict[str, Any]:
        """
        Simulates the causal downstream impact of a proposed action against the living graph.
        Identifies dependent files, devices, or constraints before execution.
        """
        affected_entities = []
        action_lower = proposed_action.lower()

        for node_id, data in self.graph.nodes(data=True):
            name = data.get("name", "").lower()
            if node_id in action_lower or (name and name in action_lower):
                neighbors = self.get_neighbors(node_id, current_only=True)
                affected_entities.append({
                    "entity_id": node_id,
                    "name": data.get("name", node_id),
                    "type": data.get("entity_type", "unknown"),
                    "dependent_connections": len(neighbors),
                    "impact_risk": "high" if len(neighbors) > 3 or data.get("entity_type") in ["hardware", "file"] else "low"
                })

        return {
            "proposed_action": proposed_action,
            "affected_entity_count": len(affected_entities),
            "affected_entities": affected_entities,
            "simulation_verdict": "safe" if all(e["impact_risk"] != "high" for e in affected_entities) else "requires_verification"
        }

    def get_graph_stats(self) -> Dict[str, Any]:
        """Returns structured metrics on nodes, edges, and entity categories."""
        types_count = {}
        for _, d in self.graph.nodes(data=True):
            t = d.get("entity_type", "unknown")
            types_count[t] = types_count.get(t, 0) + 1

        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "entity_types": types_count
        }


# Global singleton
_global_world_model: Optional[WorldModel] = None


def get_world_model() -> WorldModel:
    global _global_world_model
    if _global_world_model is None:
        _global_world_model = WorldModel()
    return _global_world_model
