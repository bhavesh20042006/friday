"""
FRIDAY World Model Tools -- SmolAgents Tools for Relational & Temporal Knowledge.

Enables CodeAgent and FRIDAY's reasoning nodes to query, infer, and update
the World Model directly during planning and problem-solving.
"""

from __future__ import annotations
import json
from typing import Optional
from smolagents import tool
from friday.brain.world_model import get_world_model
from friday.utils.logger import get_logger

log = get_logger("world_model_tools")


@tool
def query_world_model(entity: str, current_only: bool = True) -> str:
    """
    Query FRIDAY's Knowledge Graph World Model for an entity's relationships, properties, and connections.
    Use this to understand who someone is, what tools/projects are connected, and current states.

    Args:
        entity: The entity identifier or name (e.g. 'bhavesh', 'project_x', 'python', 'rtx_4050').
        current_only: If True, returns only currently active relationships. If False, returns past historical relationships too.

    Returns:
        JSON string describing the entity, its properties, and connected relationships.
    """
    try:
        wm = get_world_model()
        node = wm.get_entity(entity)
        neighbors = wm.get_neighbors(entity, current_only=current_only)

        result = {
            "entity": node.to_dict() if node else {"id": entity, "status": "not_explicitly_defined"},
            "relationships": neighbors,
            "total_connections": len(neighbors)
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return f"Error querying world model: {e}"


@tool
def record_world_fact(
    source: str,
    relation: str,
    target: str,
    is_current: bool = True,
    properties: Optional[str] = None
) -> str:
    """
    Permanently record or update a relational fact in FRIDAY's World Model.
    Supports temporal awareness (e.g., distinguishing what the user WAS doing vs what they ARE doing now).

    Args:
        source: The subject entity (e.g., 'Bhavesh', 'Project_Alpha').
        relation: The relationship type (e.g., 'USES', 'WORKING_ON', 'PREFERS', 'SIMILAR_TO', 'AUTHORED').
        target: The object entity (e.g., 'Python', 'Machine Learning', 'FastAPI').
        is_current: True if this is an active current state; False if this is historical past information.
        properties: Optional JSON string of metadata key-value pairs.

    Returns:
        Confirmation message of the stored relationship.
    """
    try:
        wm = get_world_model()
        props_dict = json.loads(properties) if properties else {}
        edge = wm.add_relationship(
            source=source,
            relation_type=relation,
            target=target,
            properties=props_dict,
            is_current=is_current
        )
        return (
            f"Successfully recorded in World Model: ({edge.source}) -[:{edge.relation_type}]-> "
            f"({edge.target}) [current={edge.is_current}, id={edge.id}]"
        )
    except Exception as e:
        return f"Error recording fact in world model: {e}"


@tool
def infer_entity_connections(entity_a: str, entity_b: str, max_hops: int = 3) -> str:
    """
    Perform multi-hop graph pathfinding and relational inference between two entities.
    Use this to discover how two seemingly unrelated concepts, projects, or technologies are linked.

    Args:
        entity_a: First entity name or identifier.
        entity_b: Second entity name or identifier.
        max_hops: Maximum path depth to search (default: 3).

    Returns:
        Summary of inferred paths and relationship chains connecting the two entities.
    """
    try:
        wm = get_world_model()
        paths = wm.infer_connection(entity_a, entity_b, max_depth=max_hops)
        if not paths:
            return f"No multi-hop connection found between '{entity_a}' and '{entity_b}' within {max_hops} hops."
        return json.dumps(paths, indent=2)
    except Exception as e:
        return f"Error inferring connections: {e}"


@tool
def get_entity_timeline(entity: str) -> str:
    """
    Retrieve the chronological history and temporal evolution of an entity over time.
    Shows past states, transitions, and current ongoing states.

    Args:
        entity: The entity name or identifier (e.g. 'bhavesh', 'project_x').

    Returns:
        Chronological timeline of changes and relations.
    """
    try:
        wm = get_world_model()
        timeline = wm.get_entity_timeline(entity)
        if not timeline:
            return f"No timeline history recorded for '{entity}'."
        return json.dumps(timeline, indent=2)
    except Exception as e:
        return f"Error retrieving timeline: {e}"
